"""Tests the examples in the documentation.

usage: python3 -I tests/docs.py <compiler> [--write]

With `--write`, terminal blocks get the real output of their command, with its colors.
"""

import fcntl
import os
import pty
import re
import struct
import subprocess
import sys
import tempfile
import termios
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ITEM = re.compile(r"^(pub |pri |!\[|fn |struct |enum |apply |ext fn |out fn |use |mod )", re.M)
FENCE = re.compile(r"^```([a-z]+)\n(.*?)^```$", re.M | re.S)
NAME = re.compile(r"// ([a-z_/]+\.ay)\n")
TIME = re.compile(r"in [\d.]+ m?s\b")
CODE = re.compile(r"\x1b(?:\[[0-?]*[ -/]*[@-~]|\].*?(?:\x07|\x1b\\))")


def program(code):
    if re.search(r"^fn main\(", code, re.M):
        return code, 0
    if ITEM.search(code):
        return code + "\nfn main() { }\n", 0
    return "fn main() {\n" + code + "}\n", 1


def expected_errors(code, shift):
    found = []
    for number, line in enumerate(code.splitlines(), 1):
        if "// error: " in line:
            found.append((number + shift, line.split("// error: ", 1)[1].strip()))
    return found


def reported_errors(text):
    return [(int(line), message) for message, line in
            re.findall(r"^error: (.*)\n\n  main\.ay:(\d+):\d+", text, re.M)]


def run(compiler, words, folder):
    done = subprocess.run([compiler, *words], cwd=folder, capture_output=True, text=True, timeout=60)
    return done.stdout, done.stderr


def run_in_terminal(compiler, words, folder):
    """The output with its colors, without the progress lines that were replaced."""
    ours, theirs = pty.openpty()
    fcntl.ioctl(theirs, termios.TIOCSWINSZ, struct.pack("4H", 24, 100, 0, 0))
    settings = {**os.environ, "TERM": "xterm-256color"}
    settings.pop("NO_COLOR", None)
    child = subprocess.Popen([compiler, *words], cwd=folder, env=settings,
                             stdin=theirs, stdout=theirs, stderr=theirs)
    os.close(theirs)
    parts = []
    while True:
        try:
            part = os.read(ours, 65536)
        except OSError:
            break
        if not part:
            break
        parts.append(part)
    os.close(ours)
    child.wait(timeout=60)
    text = b"".join(parts).decode().replace("\r\n", "\n")
    return re.sub(r"[^\n]*\r(?:\x1b\[K)?", "", text)


def plain(text):
    return TIME.sub("in T", CODE.sub("", text)).strip()


def check(compiler, page, line, code, files, shown, span):
    place = f"{page}:{line}"
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        for path, text in files.items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(text)
        source, shift = program(code)
        (folder / "main.ay").write_text(source)
        _, errors = run(compiler, ["check", "main.ay"], folder)
        expected, reported = expected_errors(code, shift), reported_errors(errors)
        if expected != reported and not shown.startswith("$ astry check"):
            return f"{place}: expected {expected}, the compiler says:\n{errors}", None
        if shown:
            command, _, answer = shown.partition("\n")
            output = run_in_terminal(compiler, command.split()[2:], folder).strip("\n")
            is_old = "--write" in sys.argv and TIME.sub("in T", answer.strip("\n")) != TIME.sub("in T", output)
            if plain(answer) != plain(output) or is_old:
                return f"{place}: `{command}` shows:\n{output}", (page, span, f"{command}\n{output}\n")
    return None


def examples(pages):
    for page in pages:
        text = page.read_text()
        blocks = list(FENCE.finditer(text))
        files = {}
        for at, block in enumerate(blocks):
            language, code = block.groups()
            if language != "astry":
                continue
            named = NAME.match(code)
            if named:
                files[named[1]] = code
                if named[1] != "main.ay":
                    continue
            shown, span = "", None
            if at + 1 < len(blocks):
                following = blocks[at + 1]
                if following[1] == "terminal":
                    shown, span = following[2], following.span(2)
            yield page, text.count("\n", 0, block.start()) + 1, code, dict(files), shown, span


def write(fixes):
    for page, (start, end), real in sorted(fixes, reverse=True):
        text = page.read_text()
        page.write_text(text[:start] + real + text[end:])


def main():
    compiler = str(Path(sys.argv[1]).resolve())
    pages = sorted(Path(__file__).parent.parent.glob("docs/content/**/*.md"))
    found = list(examples(pages))
    with ThreadPoolExecutor(4) as pool:
        results = list(pool.map(lambda one: check(compiler, *one), found))
    problems = [result for result in results if result]
    if "--write" in sys.argv:
        fixes = [fix for _, fix in problems if fix]
        write(fixes)
        problems = [problem for problem in problems if not problem[1]]
        print(f"{len(fixes)} outputs written")
    for problem, _ in problems:
        print(problem)
    print(f"{len(found) - len(problems)} examples right, {len(problems)} wrong")
    sys.exit(bool(problems) or not found)


main()
