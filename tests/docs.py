"""Tests the examples in the documentation.

usage: python3 -I tests/docs.py <compiler> [--write]

With `--write`, terminal blocks get the real output of their command.
"""

import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ITEM = re.compile(r"^(pub |pri |!\[|fn |struct |enum |apply |ext fn |out fn |use |mod )", re.M)
FENCE = re.compile(r"^```([a-z]+)\n(.*?)^```$", re.M | re.S)
NAME = re.compile(r"// ([a-z_/]+\.ay)\n")
TIME = re.compile(r"in [\d.]+ m?s\b")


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
            output, errors = run(compiler, command.split()[2:], folder)
            if TIME.sub("in T", answer).strip() != TIME.sub("in T", output + errors).strip():
                real = f"{command}\n{(output + errors).strip()}\n"
                return f"{place}: `{command}` shows:\n{output}{errors}", (page, span, real)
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
