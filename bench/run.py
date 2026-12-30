"""Compare release programs in Astry, C, and Rust: python3 bench/run.py [<astry>] [<program>...]"""

import math
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUNDS = 5
LANGUAGES = ("ay", "c", "rs")
HAS_COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ


def build(compiler, name, language, folder):
    source = str(HERE / f"{name}.{language}")
    program = str(folder / f"{name}-{language}")
    command = {
        "ay": [compiler, "build", source, "--release", "-o", program],
        "c": ["clang", "-O3", source, "-o", program],
        "rs": ["rustc", "--edition", "2024", "-C", "opt-level=3", source, "-o", program],
    }[language]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        sys.exit(f"cannot build {name}.{language}\n{result.stderr}")
    return program


def measure(program):
    start = time.perf_counter()
    result = subprocess.run([program], capture_output=True, text=True)
    taken = time.perf_counter() - start
    if result.returncode != 0:
        sys.exit(f"{program} failed\n{result.stderr}")
    return taken, result.stdout.split()


def is_same(one, other):
    def is_equal(a, b):
        try:
            return math.isclose(float(a), float(b), rel_tol=1e-6)
        except ValueError:
            return a == b

    return len(one) == len(other) and all(map(is_equal, one, other))


def ratio(value, width):
    text = f"{value:{width}.2f}x"
    return f"\033[32m{text}\033[0m" if HAS_COLOR and round(value, 2) < 1 else text


def main():
    words = sys.argv[1:]
    compiler = str(HERE.parent / "target/release/astry")
    if words and Path(words[0]).is_file():
        compiler = str(Path(words.pop(0)).resolve())
    names = words or sorted(path.stem for path in HERE.glob("*.ay"))
    with tempfile.TemporaryDirectory() as folder:
        jobs = [(name, language) for name in names for language in LANGUAGES]
        with ThreadPoolExecutor(3) as pool:
            built = pool.map(lambda job: build(compiler, *job, Path(folder)), jobs)
            programs = dict(zip(jobs, built))
        print(f"{'':8}{'Astry':>9}{'C':>9}{'Rust':>9}{'to C':>8}{'to Rust':>9}")
        to_c, to_rust = [], []
        for name in names:
            best = dict.fromkeys(LANGUAGES, math.inf)
            answers = {}
            for _ in range(ROUNDS):
                for language in LANGUAGES:
                    taken, answers[language] = measure(programs[name, language])
                    best[language] = min(best[language], taken)
            if not all(is_same(answers["ay"], answers[language]) for language in LANGUAGES):
                sys.exit(f"{name} gives different answers: {answers}")
            to_c.append(best["ay"] / best["c"])
            to_rust.append(best["ay"] / best["rs"])
            times = "".join(f"{best[language] * 1000:6.0f} ms" for language in LANGUAGES)
            print(f"{name:8}{times}{ratio(to_c[-1], 7)}{ratio(to_rust[-1], 8)}", flush=True)
        middle = [math.prod(ratios) ** (1 / len(ratios)) for ratios in (to_c, to_rust)]
        print(f"{'average':35}{ratio(middle[0], 7)}{ratio(middle[1], 8)}")


main()
