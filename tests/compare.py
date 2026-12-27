"""Compares this compiler with the Rust one: syntax trees, `check`, and error messages.

With 0 seconds it compares the files as they are, otherwise only damaged copies.

usage: compare.py <rust compiler> <this compiler> <seconds of damaged files> <seed> <main.ay>...
"""

import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time

OPERATORS = {
    "Add": "+", "Subtract": "-", "Multiply": "*", "Divide": "/", "Remainder": "%", "Join": "..",
    "ShiftLeft": "SHL", "ShiftRight": "SHR", "BitAnd": "AND", "BitXor": "XOR", "BitOr": "OR",
    "Equal": "==", "NotEqual": "!=", "Less": "<", "Greater": ">", "LessEqual": "<=",
    "GreaterEqual": ">=", "And": "and", "Xor": "xor", "Or": "or", "Negate": "-", "Not": "not",
    "BitNot": "NOT", "AddressOf": "&",
}
ESCAPES = {"n": "\n", "r": "\r", "t": "\t", "0": "\0"}
RUST = re.compile(r'''"(?:[^"\\]|\\.)*"|'(?:[^'\\]|\\u\{[^}]*\}|\\.)'|[\w.+-]+|[^\s\w]''')
OURS = re.compile(r'"(?:[^"\\]|\\.)*"|[()\[\]]|[^\s()\[\]"]+', re.S)
VALUE = re.compile(r'"[^"]*"|\d\w*|(?!(?:fn|let|if|else|match|for|in|while|loop|return|use|pub|pri|struct|enum|apply|const|break|continue|and|or|not|as)\b)[A-Za-z]\w*')
PIECES = re.compile(r'"(?:[^"\\\n]|\\.)*"|\w+|\s+|.', re.S)


def plain(text):
    def one(match):
        code = match.group(1)
        return chr(int(code[2:-1], 16)) if code[0] == "u" else ESCAPES.get(code, code)
    return re.sub(r"\\(u\{[^}]*\}|.)", one, text, flags=re.S)


def atom(word):
    if word[0] == '"':
        return ("text", plain(word[1:-1]))
    try:
        return float(word)
    except ValueError:
        return word


def rust_tree(text):
    words, at = RUST.findall(text), 0

    def value():
        nonlocal at
        word = words[at]
        at += 1
        if word in "[(":
            return ["["] + until("]") if word == "[" else until(")")
        if word[0] == "'":
            return float(ord(plain(word[1:-1])))
        if at < len(words) and words[at] == "(" and word[0].isalpha():
            at += 1
            inner = until(")")
            return inner[0] if word == "Some" else [word] + inner
        if at < len(words) and words[at] == "{" and word[0].isalpha():
            at += 1
            inner = until("}")
            if word == "Position":
                return f"{int(inner[0])}:{int(inner[1])}"
            return inner if word == "Header" else [word] + inner
        if word == "None":
            return "-"
        return OPERATORS.get(word, atom(word))

    def until(close):
        nonlocal at
        found = []
        while words[at] != close:
            if close == "}":
                at += 2
            found.append(value())
            if words[at] == ",":
                at += 1
        at += 1
        return found

    units = value()[1:]
    return [unit[:3] + unit[3] + unit[4:] for unit in units]


def our_tree(text):
    stack = [[]]
    for word in OURS.findall(text):
        if word in "([":
            stack.append(["["] if word == "[" else [])
        elif word in ")]":
            done = stack.pop()
            stack[-1].append(done)
        else:
            stack[-1].append(atom(word))
    return stack[0]


def difference(a, b, path=""):
    if isinstance(a, list) and isinstance(b, list):
        for i, (x, y) in enumerate(zip(a, b)):
            found = difference(x, y, f"{path}/{a[0] if i else ''}")
            if found:
                return found
        return "" if len(a) == len(b) else f"{path}: {len(a)} and {len(b)} parts"
    return "" if a == b else f"{path}: {str(a)[:200]} and {str(b)[:200]}"


def run(compiler, command, file):
    return subprocess.run([compiler, command, file], capture_output=True, text=True, timeout=30)


def problems(text):
    return re.sub(r"(cannot read [^\n]*?: )[^\n]*", r"\1", text)


def compare(rust, ours, file, trees=True):
    a, b = run(rust, "check", file), run(ours, "check", file)
    if a.returncode != b.returncode or problems(a.stderr) != problems(b.stderr):
        return False, f"{a.returncode} {a.stderr[:300]}--- {b.returncode} {b.stderr[:300]}"
    if not trees:
        return a.returncode == 0, ""
    a, b = run(rust, "parse", file), run(ours, "parse", file)
    if a.returncode != b.returncode or problems(a.stderr) != problems(b.stderr):
        return False, f"{a.returncode} {a.stderr[:300]}--- {b.returncode} {b.stderr[:300]}"
    if a.returncode:
        return False, ""
    return True, difference(rust_tree(a.stdout), our_tree(b.stdout))


def renamed(source):
    pieces = PIECES.findall(source)
    words = [i for i, piece in enumerate(pieces) if VALUE.fullmatch(piece)]
    for _ in range(random.choice([1, 2, 4])):
        pieces[random.choice(words)] = pieces[random.choice(words)]
    return "".join(pieces)


def damaged(source, others):
    pieces = PIECES.findall(source)
    words = [i for i, piece in enumerate(pieces) if piece.strip()]
    for _ in range(random.choice([1, 1, 2])):
        at, how = random.choice(words), random.random()
        if how < 0.35:
            pieces[at] = pieces[random.choice(words)]
        elif how < 0.6:
            pieces[at] = ""
        elif how < 0.8:
            pieces[at] += " " + random.choice(others)
        elif how < 0.9:
            pieces[at] += "\n" + random.choice(["-", "(", "[", "<", "{", "}", ";"])
        else:
            pieces[at] = random.choice(others)
    return "".join(pieces)


def main():
    rust, ours, seconds, seed = sys.argv[1], sys.argv[2], float(sys.argv[3]), int(sys.argv[4])
    files = sys.argv[5:]
    failures = 0
    for file in files if seconds == 0 else []:
        accepted, found = compare(rust, ours, file)
        if found or not accepted:
            failures += 1
        print(f"{file}: {found or ('same' if accepted else 'same errors')}")

    random.seed(seed)
    sources = [open(file).read() for file in files]
    folders = sorted({os.path.dirname(os.path.abspath(file)) for file in files})
    others = [w for s in sources for w in PIECES.findall(s) if w.strip()]
    others += ["|", "..", "self", "elif", "'a", "'x'", "1.5", "_", "&&", "..=", "comptime", "é"]
    tried = same = 0
    end = time.time() + seconds
    with tempfile.TemporaryDirectory() as folder:
        for beside in folders:
            for name in os.listdir(beside):
                path = os.path.join(beside, name)
                if name.endswith(".ay") and os.path.isfile(path):
                    shutil.copy(path, folder)
        file = os.path.join(folder, "main.ay")
        while time.time() < end:
            source = random.choice(sources)
            keeps_shape = random.random() < 0.8
            source = renamed(source) if keeps_shape else damaged(source, others)
            with open(file, "w") as out:
                out.write(source)
            tried += 1
            accepted, found = compare(rust, ours, file, not keeps_shape)
            same += accepted
            if found:
                failures += 1
                kept = os.path.join(tempfile.gettempdir(), f"astry-differs-{seed}-{tried}.ay")
                open(kept, "w").write(source)
                print(f"{kept}: {found}")
                if failures > 5:
                    break
    if tried:
        print(f"{tried} damaged files, {same} of them accepted")
    return 1 if failures else 0


sys.exit(main())
