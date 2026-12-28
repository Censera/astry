"""Runs programs that the checker accepts with AddressSanitizer, to find memory mistakes.

usage: python3 -I tests/memory_safety.py <compiler> [seed] [random programs]

It runs the saved programs, the test files, and random programs that use ownership in unusual
ways. A program with a mistake on purpose comes first, and must be caught.
"""

import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
TRIES = 160
LONGEST = 32

START = '''struct Item { name str, parts str<> }
struct Pair { left Item, right Item }
enum Slot { empty, full(Item), two { a str, b Item } }
apply Item {
    fn drop(self ^Item) { print("drop {}\\n", self^.name) }
    fn first(self ^Item) ^str { &self^.name }
    fn grow(self ^Item) { self^.parts.push("g" .. self^.name) }
    fn size(self ^const Item) usize { self^.parts.len() }
    operator +(a Item, b Item) Item { Item { a.name .. "+", b.parts.copy() } }
}
let G str[2] = ["ga", "gb"]
let H str = ""
fn make(n usize) Item { Item { "i" .. n.to_str(), <"p" .. n.to_str(), "q" .. n.to_str()> } }
fn pass(x own Item) Item { x }
fn look(x Item) usize { x.name.len() + x.parts.len() }
fn eat(x own Item) { print("eat {}\\n", x.name) }
fn eats(x own str) str { x .. "!" }
fn set(p ^str, s str) { p^ = s .. "+" .. p^ }
fn both(p ^Item, q ^const Item) { p^.parts.push(q^.name.copy()) p^.name = q^.name .. "b" }
fn pick(a ^const str, b ^const str) ^const str { if a^.len() > b^.len() { a } else { b } }
fn at(v ^Item<>, i usize) ^Item { &v^.<i> }
fn part(p ^Item) ^str { if p^.parts.len() == 0 { p^.parts.push("z") } &p^.parts.<0> }
fn global(n usize) usize { G[n % 2] = "n" .. G[n % 2] H = H .. "h" H.len() }
fn shrink() { H = "" .. "s" G[0] = "" .. "r" }
fn show(s str) { print("{}\\n", s) }
fn swap(a ^Item, b ^Item) { let t = a^ a^ = b^ b^ = t }
fn slot(n usize) Slot {
    if n % 3 == 0 {
        Slot::empty
    } else if n % 3 == 1 {
        Slot::full(make(n))
    } else {
        Slot::two { "s" .. n.to_str(), make(n) }
    }
}
fn work(n usize) {
'''

END = '''
}
fn main() {
    let n usize = 0
    while n < 4 { work(n) print("{} {}\\n", G[0], H) n += 1 }
}
'''

MISTAKE = '''fn main() {
    unsafe {
        let p = alloc str<1>
        let p.<0> = "a" .. "b"
        let q = &p.<0>
        free p
        print("{}\\n", q^)
    }
}
'''

FORMS = {
    "ownItem": ["make({number})", "{item}", "{item}", "{anyItem}.copy()", "pass({ownItem})",
                "Item { {ownText}, {ownTexts} }", "{Items}.pop()", "{ {step} {ownItem} }",
                "{ownItem} + {ownItem}", "{anyItem} + {anyItem}",
                "if {condition} { {ownItem} } else { {ownItem} }"],
    "ownText": ['"t" .. {number}.to_str()', "{text}", "{text}", "{anyText}.copy()",
                "{anyText} .. {anyText}", "eats({ownText})", "{ {step} {ownText} }",
                "if {condition} { {ownText} } else { {ownText} }"],
    "ownTexts": ["<{ownText}, {ownText}>", "{texts}", "{texts}.copy()", "{anyItem}.parts.copy()"],
    "ownItems": ["<{ownItem}, {ownItem}>", "{Items}", "{Items}.copy()"],
    "ownSlot": ["slot({number})", "Slot::full({ownItem})", "Slot::two { {ownText}, {ownItem} }",
                "{Slot}"],
    "ownPair": ["Pair { {ownItem}, {ownItem} }", "{Pair}",
                "Pair { left = {ownItem}, right = {ownItem} }"],
    "toItem": ["&{item}", "{ToItem}", "at(&{Items}, {index})",
               "if {condition} { {toItem} } else { {toItem} }"],
    "toText": ["&{text}", "{ToText}", "{item}.first()", "part({toItem})",
               "{ {step} {toText} }"],
    "readItem": ["&{anyItem}", "{ReadItem}", "{toItem}"],
    "readText": ["&{anyText}", "{ReadText}", "pick({readText}, {readText})", "{toText}"],
    "item": ["{Item}", "{Pair}.left", "{Pair}.right", "{Items}.<{index}>", "{ToItem}^"],
    "anyItem": ["{item}", "{ReadItem}^"],
    "text": ["{Text}", "{item}.name", "{item}.parts.<0>", "{Texts}.<{index}>", "{ToText}^", "H",
             "G[{index}]"],
    "anyText": ["{text}", "{anyItem}.name", "{ReadText}^"],
    "texts": ["{Texts}", "{item}.parts"],
    "condition": ["{anyText}.len() > {number}", "global({number}) % 2 == 0",
                  "{anyItem}.size() > 2", "n % 2 == 0"],
    "number": list("0123456789"),
    "index": ["0", "0", "1"],
    "leave": ["break", "continue", "return", "{ }"],
    "steps": ["{step}", "{step} {step}", "{step} {step} {step}"],
    "step": ["show({anyText})", "show({ownText})", "{item} = {ownItem}", "{text} = {ownText}",
             "{texts} = {ownTexts}", "{Items} = {ownItems}", "{Slot} = {ownSlot}",
             "{item} += {ownItem}", "{item} += {anyItem}",
             "{Pair} = {ownPair}", "{texts}.push({ownText})", "{Items}.push({ownItem})",
             "_ = {Items}.pop()", "shrink()", "_ = global({number})", "eat({ownItem})",
             "_ = {ownItem}", "_ = {ownText}", "set({toText}, {anyText})",
             "both({toItem}, {readItem})", "swap({toItem}, {toItem})", "{item}.grow()",
             'print("{}\\n", look({anyItem}))', "{ToItem} = {toItem}", "{ToText} = {toText}",
             "{ReadItem} = {readItem}", "{ReadText} = {readText}", "if {condition} { {steps} }",
             "if {condition} { {steps} } else { {steps} }", "if {condition} { {steps} {leave} }",
             "for i in 0..3 { {steps} }", "{ {steps} }",
             "for i in 0..3 { {steps} if i == 1 { {leave} } {steps} }",
             "for @Text in {texts} { {steps} }", "for @Item in {Items} { {steps} }",
             "for @Text in G { {steps} }",
             "match {ownSlot} { Slot::full(@Item) -> { {steps} }, _ -> { {steps} } }",
             "match {ownSlot} { Slot::two { @Text, @Item } -> { {steps} }, _ -> { {steps} } }"],
}
NAMES = {
    "Item": "ownItem", "Text": "ownText", "Texts": "ownTexts", "Items": "ownItems",
    "Slot": "ownSlot", "Pair": "ownPair", "ToItem": "toItem", "ToText": "toText",
    "ReadItem": "readItem", "ReadText": "readText",
}
WRITTEN = {
    "ToItem": "^Item", "ToText": "^str", "ReadItem": "^const Item", "ReadText": "^const str",
}


class Maker:
    """Writes random statements. Most are wrong, and the checker decides which ones stay."""

    def __init__(self, r):
        self.r = r
        self.known = {kind: [] for kind in NAMES}
        self.count = 0
        self.left = 0

    def name(self, kind):
        self.count += 1
        return f"{kind[0].lower()}{kind[1:]}{self.count}"

    def make(self, kind, depth):
        if kind in NAMES:
            return self.r.choice(self.known[kind]) if self.known[kind] else None
        for _ in range(12):
            self.left -= 1
            if self.left < 0:
                return None
            forms = FORMS[kind]
            if depth <= 0 and "{" in forms[0]:
                forms = forms[:3]
            made = self.fill(self.r.choice(forms), depth - 1)
            if made:
                return made
        return None

    def fill(self, form, depth):
        inside = []
        for kind in re.findall(r"@(\w+)", form):
            inside.append((kind, self.name(kind)))
        pieces = []
        for piece in re.split(r"(\{\w+\}|@\w+)", form):
            if piece.startswith("@"):
                kind, name = next(pair for pair in inside if pair[0] == piece[1:])
                self.known[kind].append(name)
                piece = name
            elif re.fullmatch(r"\{\w+\}", piece):
                piece = self.make(piece[1:-1], depth)
                if piece is None:
                    break
            pieces.append(piece)
        for kind, name in inside:
            if name in self.known[kind]:
                self.known[kind].remove(name)
        return None if piece is None else "".join(pieces)

    def declaration(self, kind, depth):
        value = self.make(NAMES[kind], depth)
        if value is None:
            return None, None, None
        name = self.name(kind)
        return f"let {name} {WRITTEN.get(kind, '')} = {value}", kind, name


def run(command, folder, seconds=30, **variables):
    return subprocess.run(
        command, cwd=folder, capture_output=True, text=True, errors="replace",
        stdin=subprocess.DEVNULL, timeout=seconds, env={**os.environ, **variables},
    )


def random_program(compiler, folder, r):
    maker, lines = Maker(r), []
    start = START if r.random() < 0.5 else re.sub(r"    fn drop.*\n", "", START)
    for at in range(TRIES):
        kind = None
        maker.left = 400
        depth = r.choice([3, 5, 7])
        if at < 2 * len(NAMES):
            line, kind, name = maker.declaration(list(NAMES)[at % len(NAMES)], depth)
        elif r.random() < 0.15:
            line, kind, name = maker.declaration(r.choice(list(NAMES)), depth)
        else:
            line = maker.make("step", depth)
        is_dull = line and kind is None and len(line) < 40 and r.random() < 0.6
        if line is None or len(line) > 600 or is_dull:
            continue
        source = start + "\n".join([*lines, line]) + END
        (folder / "main.ay").write_text(source)
        checked = run([compiler, "check", "main.ay"], folder)
        if checked.returncode not in (0, 1):
            raise RuntimeError(f"the checker stopped\n{checked.stderr[:500]}")
        if checked.returncode == 0:
            lines.append(line)
            if kind:
                maker.known[kind].append(name)
        if len(lines) == LONGEST:
            break
    return {"main.ay": start + "\n".join(lines) + END}


def saved_programs():
    text = (PROJECT / "tests/programs.txt").read_text()
    for at, case in enumerate(re.split(r"^===\n", text, flags=re.M)):
        parts = re.findall(r"^--- (\S+)\n(.*?)(?=^--- |\Z)", case, re.M | re.S)
        files = {name: body for name, body in parts if name != "answer"}
        answer = dict(parts).get("answer", "")
        if files and not answer.startswith("E "):
            yield f"saved program {at}", files


def test_files():
    for file in sorted((PROJECT / "tests").glob("*.ay")):
        text = file.read_text()
        names = re.findall(r"^!\[test\]\s*(?:pub )?fn (\w+)", text, re.M)
        if names and "fn main(" not in text:
            calls = "".join(f"    {name}()\n" for name in names)
            text = text.replace("![test]\n", "") + f"\nfn main() {{\n{calls}}}\n"
            yield file.name, {"main.ay": text}


def mistake_in(compiler, folder, runtime, is_compared):
    options, path = ["--release"], os.environ["PATH"]
    if not is_compared:
        options, path = [], f"{runtime.parent / 'no-clang'}:{path}"
    command = [compiler, "build", "main.ay", "-o", "fast", "--emit-llvm", *options]
    built = run(command, folder, PATH=path)
    if built.returncode:
        return f"does not build\n{built.stderr[:900]}"
    code = (folder / "fast.ll").read_text()
    code = re.sub(r"^(define .*\)) \{$", r"\1 sanitize_address {", code, flags=re.M)
    (folder / "slow.ll").write_text(code)
    clang = ["clang", "-O0", "-w", "-Wno-override-module", "-fsanitize=address", "-pthread"]
    built = run([*clang, "slow.ll", str(runtime), "-o", "slow", "-lm"], folder)
    if built.returncode:
        return f"does not link\n{built.stderr[:500]}"
    options = "detect_leaks=1:exitcode=99:detect_stack_use_after_return=1"
    slow = run(["./slow"], folder, ASAN_OPTIONS=options)
    if "Sanitizer" in slow.stderr:
        return slow.stderr[:1500]
    if is_compared:
        fast = run(["./fast"], folder)
        if (fast.returncode, fast.stdout) != (slow.returncode, slow.stdout):
            return "the optimized program prints something else"
    return ""


def work(job):
    compiler, base, runtime, name, files, seed, is_compared = job
    folder = base / re.sub(r"\W", "-", name)
    folder.mkdir()
    try:
        if files is None:
            files = random_program(compiler, folder, random.Random(seed))
        for path, text in files.items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(text)
        return name, mistake_in(compiler, folder, runtime, is_compared), files
    except (RuntimeError, subprocess.TimeoutExpired) as error:
        return name, str(error), files or {}
    finally:
        shutil.rmtree(folder)


def main():
    compiler = str(Path(sys.argv[1]).resolve())
    seed = sys.argv[2] if len(sys.argv) > 2 else str(random.randrange(10**9))
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    print(f"seed {seed}, {count} random programs", flush=True)
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)
        runtime = base / "runtime.o"
        command = ["clang", "-O1", "-w", "-g", "-fsanitize=address", "-c", "-o", str(runtime)]
        subprocess.run([*command, str(PROJECT / "runtime/astry.c")], check=True)

        (base / "no-clang").mkdir()
        (base / "no-clang/clang").write_text("#!/bin/sh\n")
        (base / "no-clang/clang").chmod(0o755)

        planted = (compiler, base, runtime, "planted", {"main.ay": MISTAKE}, "", True)
        if "AddressSanitizer" not in work(planted)[1]:
            print("failed: the mistake on purpose was not caught")
            sys.exit(1)

        jobs = [
            (compiler, base, runtime, name, files, "", False) for name, files in saved_programs()
        ]
        jobs += [(compiler, base, runtime, name, files, "", True) for name, files in test_files()]
        jobs += [
            (compiler, base, runtime, f"random program {at}", None, f"{seed}/{at}", True)
            for at in range(count)
        ]
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            results = list(pool.map(work, jobs))
    wrong = [result for result in results if result[1]]
    for name, why, files in wrong[:5]:
        print(f"--- {name}\n{why}\n{files.get('main.ay', '')[-4000:]}")
    print(f"{len(results) - len(wrong)} right, {len(wrong)} wrong")
    sys.exit(bool(wrong))


main()
