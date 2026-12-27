"""Tests what `astry test` prints. usage: python3 -I tests/test_command.py <compiler>"""

import subprocess
import sys
import tempfile
from pathlib import Path

EXPECT = "pub fn expect(ok bool) require { ok } { }\n"


def run(compiler, folder, *words):
    command = [compiler, *words]
    result = subprocess.run(command, cwd=folder, capture_output=True, text=True, timeout=60)
    return result.returncode, result.stdout, result.stderr


def results_of(compiler):
    source = (
        "use other\n![test] fn first() { other::expect(1 + 1 == 2) }\n"
        "![test,] fn second() { print(\"hello\\n\") other::expect(1 > 2) }\n"
        "![test]\nfn third() { let v = <1> _ = v.pop() _ = v.pop() }\n"
    )
    other = "mod other\n" + EXPECT + "![test] pub fn inner() require { true } { }\n"
    printed = (
        "ok      main::first\nhello\nFAILED  main::second\nFAILED  main::third\n"
        "ok      other::inner\n2 passed, 2 failed\n"
    )
    reported = (
        "error: this call breaks the `require` at other.ay:2:24\n  main.ay:3:41\n"
        "error: this vector is empty\n  main.ay:5:42\n"
    )
    found = []
    with tempfile.TemporaryDirectory() as folder:
        main = Path(folder, "main.ay")
        main.write_text(source)
        Path(folder, "other.ay").write_text(other)
        for mode in ([], ["--release"], ["--no-stack-check"]):
            result = run(compiler, folder, "test", "main.ay", *mode)
            found.append((f"test {mode}", (1, printed, reported), result))
        shown = (
            "error: a program needs `fn main` in its main file\n  main.ay:1:1\n"
            "  1 | use other\n    | ^^^\n\n1 error\n"
        )
        no_main = (1, "", shown)
        found.append(("no main", no_main, run(compiler, folder, "check", "main.ay")))
        main.write_text(source + "fn main() { print(\"run\") }\n")
        found.append(("run", (0, "run", ""), run(compiler, folder, "run", "main.ay")))
        _, _, _ = run(compiler, folder, "build", "main.ay", "--emit-llvm")
        text = Path(folder, "main.ll").read_text()
        found.append(("left out", False, "main::first" in text or "other::inner" in text))
        main.write_text("fn main() { }")
        none = (0, "There are no tests.\n", "")
        found.append(("no tests", none, run(compiler, folder, "test", "main.ay")))
        refusal = "error: `test` does not keep files, use `build` for `-o` and `--emit-llvm`\n"
        found.append(("-o", (1, "", refusal), run(compiler, folder, "test", "main.ay", "-o", "x")))
    return found


def main():
    results = results_of(str(Path(sys.argv[1]).resolve()))
    wrong = [result for result in results if result[1] != result[2]]
    for name, wanted, found in wrong:
        print(f"--- {name}\nwanted: {wanted}\nfound:  {found}")
    print(f"{len(results) - len(wrong)} right, {len(wrong)} wrong")
    sys.exit(bool(wrong))


main()
