"""Runs the compiler itself with sanitizers, on correct, wrong, and damaged source files.

usage: python3 -I tests/compiler_memory.py <compiler> [seed] [damaged files]

It also runs programs with several threads with ThreadSanitizer. A program with a data race on
purpose must be caught in one of 20 runs, because its threads do not meet in every run.
"""

import importlib.util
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
SETTINGS = {
    "ASAN_OPTIONS": "detect_leaks=1:exitcode=99:detect_stack_use_after_return=1",
    "MSAN_OPTIONS": "exitcode=99",
    "TSAN_OPTIONS": "exitcode=99",
}
PIECES = [
    "{", "}", "(", ")", "<", ">", "[", "]", "^", "&", ".", ",", ";", "->", "=", "own", "let", "fn",
    "ext", "raw", "match", "for", "return", "unsafe", "0", "-1", '"', "'", "\\", "é", "\0", "/*",
    "![", "None", "copy()", "from", "99999999999999999999", "\n",
]
THREADS = """ext fn pthread_create(thread ^u64, how raw ^u8, start Work, p raw ^u8) i32
ext fn pthread_join(thread u64, result raw ^raw ^u8) i32
type Work = raw fn(p raw ^u8) raw ^u8
let total = 0
fn text(n i32) str { "text" .. n.to_str() }
fn exercise_memory() {
    let all str<> = <>
    for i in 0..300 {
        all.push(text(i))
        unsafe {
            let m = alloc str<4>
            for j in 0..4 { let m.<j> = text(j) }
            resize m<8>
            let q = &m.<3>
            for j in 0..4 { _ = own m.<j> }
            _ = q.distance(m)
            free m
        }
    }
}
out fn work(p raw ^u8) raw ^u8 {
    CHANGE
    None
}
fn start(f Work) u64 { let t u64 = 0 _ = unsafe { pthread_create(&t, None, f, None) } t }
fn main() {
    let all = <start(work), start(work), start(work)>
    for t in all { _ = unsafe { pthread_join(t, None) } }
    println("fine {}", total)
}
"""


def load_test():
    spec = importlib.util.spec_from_file_location("safety", PROJECT / "tests/memory_safety.py")
    sys.dont_write_bytecode = True
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def build(code, kind, flags, folder, level="-O1"):
    marked = re.sub(r"^(define .*\)[^{]*)\{$", rf"\1sanitize_{kind} {{", code, flags=re.M)
    (folder / f"{kind}.ll").write_text(marked)
    command = ["clang", level, "-g", "-w", "-Wno-override-module", "-pthread", *flags]
    subprocess.run([*command, str(folder / f"{kind}.ll"), "-o", str(folder / kind), "-lm"], check=True)
    return str(folder / kind)


def llvm_of(compiler, source, folder, *options):
    command = [compiler, "build", source, "-o", "made", "--emit-llvm", *options]
    subprocess.run(command, cwd=folder, capture_output=True, check=True)
    return (folder / "made.ll").read_text()


def damaged(r, files):
    name = r.choice(sorted(files))
    text = files[name]
    for _ in range(r.choice([1, 1, 2, 5])):
        at, piece = r.randrange(len(text) + 1), r.choice(PIECES)
        end = r.choice([at, at, at + 1, at + r.randrange(40)])
        text = text[:at] + piece * r.choice([0, 1, 1]) + text[end:]
    return {**files, name: text}


def wrong_in(job):
    safety, programs, base, number, files = job
    folder = base / f"case{number}"
    for name, text in files.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(text)
    try:
        for program in programs:
            command = [program, "check", "main.ay"]
            result = safety.run(command, folder, 60, **SETTINGS)
            if result.returncode not in (0, 1) or "runtime error:" in result.stderr:
                return result.stderr[:1500], files
        return "", files
    except subprocess.TimeoutExpired as error:
        return str(error), files
    finally:
        shutil.rmtree(folder)


def threads_are_safe(safety, compiler, base):
    for change, wanted in (("exercise_memory()", 0), ("total += 1", 99)):
        for options in ([], ["--release"]):
            (base / "main.ay").write_text(THREADS.replace("CHANGE", change))
            code = llvm_of(compiler, "main.ay", base, *options)
            program = build(code, "thread", ["-fsanitize=thread"], base)
            for _ in range(20 if wanted else 1):
                result = safety.run([program], base, 60, **SETTINGS)
                if result.returncode:
                    break
            if result.returncode != wanted:
                return f"threads {options} {change!r}: exit {result.returncode}, wanted {wanted}\n{result.stderr[:2000]}"
    return ""


def main():
    compiler = str(Path(sys.argv[1]).resolve())
    seed = sys.argv[2] if len(sys.argv) > 2 else str(random.randrange(10**9))
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 1000
    safety = load_test()
    print(f"seed {seed}, {count} damaged files", flush=True)
    with tempfile.TemporaryDirectory() as folder, ThreadPoolExecutor(os.cpu_count()) as pool:
        base = Path(folder)
        code = llvm_of(compiler, str(PROJECT / "src/main.ay"), base, "--release")
        kinds = safety.SANITIZERS.items()
        made = [pool.submit(build, code, kind, flags, base) for kind, (flags, _) in kinds]
        threads = pool.submit(threads_are_safe, safety, compiler, base)
        programs = [each.result() for each in made]

        wrong = [(threads.result(), {})] if threads.result() else []
        for program in programs:
            command = [program, "build", str(PROJECT / "src/main.ay"), "-o", program + "-out"]
            result = safety.run(command, base, 300, **SETTINGS)
            if result.returncode:
                wrong.append((result.stderr[:1500], {}))

        cases = [files for _, files in safety.every_program()]
        r = random.Random(seed)
        good = [files for files in cases if "main.ay" in files]
        cases += [damaged(r, r.choice(good)) for _ in range(count)]
        jobs = [(safety, programs, base, at, files) for at, files in enumerate(cases)]
        wrong += [result for result in pool.map(wrong_in, jobs) if result[0]]
    for why, files in wrong[:5]:
        print(f"--- {why}")
        for name, text in files.items():
            print(f"{name}\n{text[:1500]}")
    print(f"{len(cases) + len(programs) + 1 - len(wrong)} right, {len(wrong)} wrong")
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
