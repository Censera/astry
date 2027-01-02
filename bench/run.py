"""Compare release programs with other languages: python3 bench/run.py [<astry>] [<program>...]"""

import math
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROUNDS = 15
ASTRY = "Astry"
TOOLS = {
    ASTRY: "clang",
    "C": "clang",
    "Rust": "rustc",
    "Zig safe": "zig",
    "Zig fast": "zig",
    "Odin": "odin",
    "C#": "dotnet",
}
HAS_COLOR = sys.stdout.isatty() and "NO_COLOR" not in os.environ
QUIET = {"DOTNET_CLI_TELEMETRY_OPTOUT": "1", "DOTNET_NOLOGO": "1"}


def zig(source, program, mode):
    cache = str(HERE.parent / "target/zig-cache")
    options = ["-O", mode, "-mcpu", "baseline", "--cache-dir", cache]
    return ["zig", "build-exe", source, *options, f"-femit-bin={program}"]


def build(compiler, name, language, folder):
    source = str(HERE / name)
    program = str(folder / f"{name}-{list(TOOLS).index(language)}")
    command = {
        ASTRY: [compiler, "build", f"{source}.ay", "--release", "-o", program],
        "C": ["clang", "-O3", f"{source}.c", "-o", program],
        "Rust": ["rustc", "--edition", "2024", "-C", "opt-level=3", f"{source}.rs", "-o", program],
        "Zig safe": zig(f"{source}.zig", program, "ReleaseSafe"),
        "Zig fast": zig(f"{source}.zig", program, "ReleaseFast"),
        "Odin": [
            *("odin", "build", f"{source}.odin", "-file", "-o:speed", "-microarch:x86-64"),
            f"-out:{program}",
        ],
        "C#": [
            *("dotnet", "build", f"{source}.cs", "-c", "Release", "-p:PublishAot=false"),
            *("-o", f"{program}-files"),
        ],
    }[language]
    result = subprocess.run(command, capture_output=True, text=True, env=os.environ | QUIET)
    if result.returncode != 0:
        sys.exit(f"cannot build {name} in {language}\n{result.stdout}{result.stderr}")
    return f"{program}-files/{name}" if language == "C#" else program


def run(command):
    start = time.perf_counter()
    result = subprocess.run(command, capture_output=True, text=True)
    taken = time.perf_counter() - start
    if result.returncode != 0:
        sys.exit(f"{command[-1]} failed\n{result.stderr}")
    return taken, result


def is_same(one, other):
    def is_equal(a, b):
        try:
            return math.isclose(float(a), float(b), rel_tol=1e-6)
        except ValueError:
            return a == b

    return len(one) == len(other) and all(map(is_equal, one, other))


def measure(name, programs, meter):
    best = dict.fromkeys(programs, math.inf)
    answers = {}
    for _ in range(ROUNDS):
        for language, program in programs.items():
            taken, result = run([program])
            best[language] = min(best[language], taken)
            answers[language] = result.stdout.split()
    if not all(is_same(answers[ASTRY], answer) for answer in answers.values()):
        sys.exit(f"{name} gives different answers: {answers}")
    memory = {}
    for language, program in programs.items():
        _, result = run([meter, program])
        memory[language] = int(result.stderr.split()[-1]) / 1024
    return best, memory


def row(title, cells):
    print(f"{title:8}" + "".join(cells), flush=True)


def mark(text, is_best):
    return f"\033[32m{text}\033[0m" if HAS_COLOR and is_best else text


def compare(title, results, languages):
    print(f"\n{title}, 1.00 is the best")
    row("", [f"{language:>10}" for language in languages])
    ratios = {language: [] for language in languages}
    for name, values in results.items():
        best = min(values.values())
        for language in languages:
            ratios[language].append(values[language] / best)
        row(name, [mark(f"{ratios[each][-1]:10.2f}", values[each] == best) for each in languages])
    averages = [math.prod(each) ** (1 / len(each)) for each in ratios.values()]
    best = min(averages)
    row("average", [mark(f"{value / best:10.2f}", value == best) for value in averages])


def main():
    words = sys.argv[1:]
    compiler = str(HERE.parent / "target/release/astry")
    if words and Path(words[0]).is_file():
        compiler = str(Path(words.pop(0)).resolve())
    names = words or sorted(path.stem for path in HERE.glob("*.ay"))
    languages = [language for language, tool in TOOLS.items() if shutil.which(tool)]
    missing = [language for language in TOOLS if language not in languages]
    if missing:
        print(f"not installed: {', '.join(missing)}\n")
    with tempfile.TemporaryDirectory() as folder:
        meter = f"{folder}/memory"
        subprocess.run(["clang", "-O2", "-static", HERE / "memory.c", "-o", meter], check=True)
        jobs = [(name, language) for name in names for language in languages]
        with ThreadPoolExecutor(3) as pool:
            built = pool.map(lambda job: build(compiler, *job, Path(folder)), jobs)
            programs = dict(zip(jobs, built))
        times, memories = {}, {}
        print("Time in ms")
        row("", [f"{language:>10}" for language in languages])
        for name in names:
            own = {language: programs[name, language] for language in languages}
            times[name], memories[name] = measure(name, own, meter)
            row(name, [f"{value * 1000:10.0f}" for value in times[name].values()])
    print("\nMost memory in MB")
    row("", [f"{language:>10}" for language in languages])
    for name, values in memories.items():
        row(name, [f"{value:10.2f}" for value in values.values()])
    compare("Time", times, languages)
    compare("Memory", memories, languages)


main()
