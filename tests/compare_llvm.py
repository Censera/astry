"""Compares the LLVM text of this compiler with that of the Rust one.

usage: python3 -I compare_llvm.py <rust compiler> <this compiler> <files>...

`programs.txt` stands for every program in it. Programs that the Rust compiler
rejects are skipped. `clang` is replaced, so nothing is linked.
"""

import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

MODES = [[], ["--no-stack-check"], ["--release"]]


def text_of(compiler, file, mode, output, environment):
    command = [compiler, "build", file.name, "--emit-llvm", "-o", output, *mode]
    result = subprocess.run(
        command, capture_output=True, text=True, timeout=60, cwd=file.parent, env=environment
    )
    made = Path(f"{output}.ll")
    if result.returncode or not made.exists():
        return None, f"exit {result.returncode}: {result.stderr[:300]}"
    text = made.read_text()
    made.unlink()
    return text, ""


def compare(job):
    rust, ours, file, mode, folder, number, environment = job
    wanted, _ = text_of(rust, file, mode, f"{folder}/{number}a", environment)
    if wanted is None:
        return "skipped", ""
    found, why = text_of(ours, file, mode, f"{folder}/{number}b", environment)
    if found == wanted:
        return "same", ""
    if found is None:
        return "different", f"--- {file} {mode}\n{why}"
    for at, (a, b) in enumerate(zip(wanted.split("\n"), found.split("\n"))):
        if a != b:
            return "different", f"--- {file} {mode} line {at + 1}\nrust: {a[:300]}\nours: {b[:300]}"
    return "different", f"--- {file} {mode}\nonly the length differs"


def unpack(saved, folder):
    mains = []
    for number, program in enumerate(saved.read_text().split("===\n")[1:]):
        parts = re.split(r"^--- (.*)\n", program, flags=re.M)[1:]
        for name, source in zip(parts[::2], parts[1::2]):
            if name != "answer":
                file = folder / str(number) / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text(source.removesuffix("\n"))
        mains.append(folder / str(number) / "main.ay")
    return mains


def main():
    rust, ours = (str(Path(name).resolve()) for name in sys.argv[1:3])
    counts = {}
    with tempfile.TemporaryDirectory() as folder:
        tools = Path(folder) / "tools"
        tools.mkdir()
        clang = tools / "clang"
        clang.write_text("#!/bin/sh\nexit 0\n")
        clang.chmod(0o755)
        environment = {**os.environ, "PATH": f"{tools}:{os.environ['PATH']}", "TMPDIR": folder}
        files = []
        for name in sys.argv[3:]:
            path = Path(name).resolve()
            files += unpack(path, Path(folder)) if path.suffix == ".txt" else [path]
        jobs = [
            (rust, ours, file, mode, folder, f"{at}-{i}", environment)
            for at, file in enumerate(files)
            for i, mode in enumerate(MODES)
        ]
        shown = 0
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            for result, details in pool.map(compare, jobs):
                counts[result] = counts.get(result, 0) + 1
                if details and shown < 8:
                    shown += 1
                    print(details)
    print(counts)
    sys.exit("different" in counts)


main()
