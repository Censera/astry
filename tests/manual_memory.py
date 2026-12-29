"""Checks that debug programs stop at mistakes in `unsafe`, and only at mistakes.

usage: python3 -I tests/manual_memory.py <compiler> [seed] [programs]

Python keeps its own record of all memory while it writes a random program. It knows what the
program prints, and at which line and why a debug program has to stop. Programs without a
mistake also run in release with sanitizers, and must print the same.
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
START = """struct Item { small u8, text str }
fn at(n i64) i64 { n }
fn size(n i64) usize { n as usize }
fn item(n i32) Item { Item { small = (n % 100) as u8, text = "t" .. n.to_str() } }
fn main() {
unsafe {
"""
SIZES = {"u8": 1, "i32": 4, "i64": 8, "str": 16, "Item": 24}
OWNERS = ("str", "Item")

GONE = {
    "free": "this memory was already freed at",
    "resize": "this memory was moved by the `resize` at",
}
LEAVES = "this pointer would leave the memory from"
PLACE = "this place is outside the memory from"
EMPTY = "this place is empty, put a value in it with `let` first"
HOLDS = "this place still holds a value, take it out or replace it without `let`"
NONE = "this pointer is `None`, so it points to nothing"


class Stops(Exception):
    """A debug program has to stop here."""


class Block:
    def __init__(self, ty, count, line):
        self.ty, self.places, self.line = ty, [None] * count, line
        self.gone = None

    def end(self, how, line):
        self.gone = (GONE[how], line)


class Program:
    def __init__(self, r, may_fail):
        self.r, self.may_fail = r, may_fail
        self.lines, self.output, self.stop = [], [], None
        self.pointers = {}
        self.count = 0

    @property
    def line(self):
        return START.count("\n") + len(self.lines) + 1

    def find(self, pointer):
        """The block of a pointer, as the checks have to see it."""
        block, offset = pointer
        if block is None:
            raise Stops(NONE)
        if block.gone:
            raise Stops(*block.gone)
        return block

    def place(self, pointer, index, count=1):
        block = self.find(pointer)
        first = pointer[1] + index
        if first < 0 or first + count > len(block.places):
            raise Stops(PLACE, block.line)
        return block, first

    def value(self, ty):
        n = self.r.randrange(100)
        return n, {"str": f'"s" .. {n}.to_str()', "Item": f"item({n})"}.get(ty, str(n))

    def shown(self, ty, value):
        return {"str": f"s{value}", "Item": f"{value} t{value}"}.get(ty, str(value))

    def index(self, pointer):
        block, offset = pointer
        if block is None:
            return self.r.randrange(3)
        room = len(block.places)
        if self.r.random() < 0.25:
            return self.r.randrange(-3, room + 4) - offset
        return self.r.randrange(max(room, 1)) - offset

    def step(self):
        r = self.r
        names = list(self.pointers)
        kind = r.choice([
            "alloc", "put", "put", "put", "put", "replace", "read", "read", "take", "take", "fill",
            "free", "resize", "move", "move", "distance", "same", "part", "bytes", "none", "all",
        ]) if names else "alloc"
        if kind in ("alloc", "none"):
            if len(names) > 9:
                return None
            ty = r.choice(list(SIZES))
            self.count += 1
            name = f"p{self.count}"
            if kind == "none":
                return f"let {name} raw ^{ty} = None", lambda: self.keep(name, ty, (None, 0))
            count = r.choice([0, 1, 2, 3, 4, 5, 9, 40])
            block = Block(ty, count, self.line)
            made = f"let {name} = alloc {ty}<size({count})>"
            return made, lambda: self.keep(name, ty, (block, 0))

        name = r.choice(names)
        ty, pointer = self.pointers[name]
        index = self.index(pointer)
        where = f"{name}.<at({index})>" if index or r.random() < 0.5 else f"{name}^"
        value, text = self.value(ty)
        return getattr(self, f"do_{kind}")(name, ty, pointer, index, where, value, text)

    def keep(self, name, ty, pointer):
        self.pointers[name] = (ty, pointer)

    def do_put(self, name, ty, pointer, index, where, value, text):
        def run():
            block, at = self.place(pointer, index)
            if ty in OWNERS and block.places[at] is not None:
                raise Stops(HOLDS)
            block.places[at] = value
        return f"let {where} = {text}", run

    def filled(self, pointer, index):
        block, at = self.place(pointer, index)
        if block.places[at] is None:
            raise Stops(EMPTY)
        return block, at

    def do_replace(self, name, ty, pointer, index, where, value, text):
        def run():
            block, at = self.filled(pointer, index)
            block.places[at] = value
        return f"{where} = {text}", run

    def do_read(self, name, ty, pointer, index, where, value, text):
        def run():
            block, at = self.filled(pointer, index)
            self.output.append(self.shown(ty, block.places[at]))
        if ty == "Item":
            return f'println("{{}} {{}}", {where}.small, {where}.text)', run
        return f'println("{{}}", {where})', run

    def do_take(self, name, ty, pointer, index, where, value, text):
        if ty not in OWNERS:
            return None

        def run():
            block, at = self.filled(pointer, index)
            block.places[at] = None
        return f"_ = own {where}", run

    def do_part(self, name, ty, pointer, index, where, value, text):
        if ty != "Item":
            return None

        def run():
            block, at = self.filled(pointer, index)
            block.places[at] = value
        return f"{where}.text = \"t{value}\" {where}.small = {value}", run

    def do_fill(self, name, ty, pointer, index, where, value, text):
        if ty in OWNERS:
            return None
        count = self.r.randrange(5)

        def run():
            if count:
                block, at = self.place(pointer, index, count)
                block.places[at:at + count] = [value] * count
        return f"{name}.<at({index})..at({index + count})> = {value}", run

    def do_all(self, name, ty, pointer, index, where, value, text):
        block, offset = pointer
        if block is None or ty in OWNERS:
            return None
        count = len(block.places) + (self.r.random() < 0.1)

        def run():
            if count:
                self.place(pointer, -offset)
                self.place(pointer, count - 1 - offset)
            for at in range(count):
                found, first = self.place(pointer, at - offset)
                found.places[first] = at
        body = f"let {name}.<i> = (i{offset:+}) as {ty}".replace("+0", "")
        return f"for i in at({-offset})..at({count - offset}) {{ {body} }}", run

    def do_free(self, name, ty, pointer, index, where, value, text):
        def run():
            block = pointer[0]
            if block is None:
                return
            self.find(pointer)
            if pointer[1]:
                raise Stops("`free` needs the pointer to the start of the memory from", block.line)
            if ty in OWNERS and any(value is not None for value in block.places):
                raise Stops(
                    "a place in this memory still holds a value, take it out with `own` first")
            block.end("free", self.line)
        return f"free {name}", run

    def do_resize(self, name, ty, pointer, index, where, value, text):
        count = self.r.randrange(12)
        line = self.line

        def run():
            block = pointer[0]
            if block is None:
                self.pointers[name] = (ty, (Block(ty, count, line), 0))
                return
            self.find(pointer)
            if pointer[1]:
                raise Stops(
                    "`resize` needs the pointer to the start of the memory from", block.line)
            if ty in OWNERS and any(value is not None for value in block.places[count:]):
                raise Stops(
                    "this cuts off a place that still holds a value, take it out with `own` first")
            new = Block(ty, count, block.line)
            new.places = (block.places + [None] * count)[:count]
            block.end("resize", line)
            self.pointers[name] = (ty, (new, 0))
        return f"resize {name}<size({count})>", run

    def do_move(self, name, ty, pointer, index, where, value, text):
        block, offset = pointer
        if len(self.pointers) > 9:
            return None
        self.count += 1
        new = f"p{self.count}"
        if self.r.random() < 0.3:
            return f"let {new} = {name}", lambda: self.keep(new, ty, pointer)

        def run():
            if block is None and index == 0:
                self.keep(new, ty, pointer)
                return
            self.find(pointer)
            if not 0 <= offset + index <= len(block.places):
                raise Stops(LEAVES, block.line)
            self.keep(new, ty, (block, offset + index))
        return f"let {new} = &{where}", run

    def do_distance(self, name, ty, pointer, index, where, value, text):
        others = [other for other, (kind, _) in self.pointers.items() if kind == ty]
        other = self.r.choice(others)
        second = self.pointers[other][1]

        def run():
            if (pointer[0] is None) != (second[0] is None):
                raise Stops("these pointers belong to different memory, so there is no distance")
            if pointer[0] is not None:
                if self.find(pointer) is not self.find(second):
                    raise Stops(
                        "these pointers belong to different memory, so there is no distance")
            self.output.append(str(pointer[1] - second[1]))
        return f'println("{{}}", {name}.distance({other}))', run

    def do_same(self, name, ty, pointer, index, where, value, text):
        def run():
            self.output.append("true" if pointer[0] is None else "false")
        return f'println("{{}}", {name} == None)', run

    def do_bytes(self, name, ty, pointer, index, where, value, text):
        if ty not in ("i32", "i64") or pointer[0] is None:
            return None
        size, extra = SIZES[ty], self.r.randrange(SIZES[ty])

        def run():
            block, at = self.filled(pointer, index)
            self.output.append(str(block.places[at] >> 8 * extra & 255))
        return f'println("{{}}", ({name} as raw ^u8).<at({index * size + extra})>)', run

    def write(self, length):
        while len(self.lines) < length:
            made = self.step()
            if made is None:
                continue
            text, run = made
            before = len(self.output)
            try:
                run()
            except Stops as stop:
                del self.output[before:]
                if not self.may_fail or self.r.random() < 0.5:
                    continue
                self.stop = (*stop.args, None)[:2]
                self.stop_line = self.line
                self.lines.append(text)
                return self
            self.lines.append(text)
        self.finish()
        return self

    def finish(self):
        """Frees everything, or forgets one block on purpose."""
        blocks = {}
        for name, (ty, (block, offset)) in self.pointers.items():
            if block and not block.gone and offset == 0:
                blocks.setdefault(block, name)
        for block, name in blocks.items():
            if self.may_fail and not self.stop and self.r.random() < 0.2:
                self.stop, self.stop_line = ("this memory was never freed", None), block.line
                continue
            if block.ty in OWNERS:
                for at, value in enumerate(block.places):
                    if value is not None:
                        self.lines.append(f"_ = own {name}.<{at}>")
            self.lines.append(f"free {name}")

    @property
    def source(self):
        return START + "\n".join(self.lines) + "\n}\n}\n"


def load_test():
    spec = importlib.util.spec_from_file_location("safety", PROJECT / "tests/memory_safety.py")
    sys.dont_write_bytecode = True
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def wrong_in(safety, compiler, folder, runtime, program):
    (folder / "main.ay").write_text(program.source)
    built = safety.run([compiler, "build", "main.ay", "-o", "main"], folder)
    if built.returncode:
        return f"does not build\n{built.stderr[:900]}"
    result = safety.run(["./main"], folder)
    printed = result.stdout.splitlines()
    if printed != program.output:
        return f"printed {printed[-5:]}, wanted {program.output[-5:]}\n{result.stderr[:300]}"
    if program.stop is None:
        if result.returncode or result.stderr:
            return f"stopped without a mistake\n{result.stderr[:300]}"
        return safety.mistake_in(compiler, folder, runtime, True)
    message, line = program.stop
    shape = r"error: (.*?)(?: main\.ay:(\d+):\d+)?\n  main\.ay:(\d+):\d+\n"
    found = re.fullmatch(shape, result.stderr)
    if result.returncode != 101 or not found:
        return f"did not stop at line {program.stop_line}: {message}\n{result.stderr[:300]}"
    is_right = found[1] == message and (not line or int(found[2] or 0) == line)
    if not is_right or int(found[3]) != program.stop_line:
        return f"wanted {message} {line} at line {program.stop_line}, found\n{result.stderr[:300]}"
    return ""


def work(job):
    safety, compiler, base, number, seed = job
    folder = base / f"program{number}"
    folder.mkdir()
    r = random.Random(f"{seed}/{number}")
    program = Program(r, may_fail=number % 4 != 0).write(r.choice([8, 20, 50]))
    try:
        return program, wrong_in(safety, compiler, folder, base / "runtime.o", program)
    except subprocess.TimeoutExpired as error:
        return program, str(error)
    finally:
        shutil.rmtree(folder)


def main():
    compiler = str(Path(sys.argv[1]).resolve())
    seed = sys.argv[2] if len(sys.argv) > 2 else str(random.randrange(10**9))
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 200
    safety = load_test()
    print(f"seed {seed}, {count} programs", flush=True)
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)
        safety.build_runtimes(base)
        jobs = [(safety, compiler, base, number, seed) for number in range(count)]
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            results = list(pool.map(work, jobs))
    wrong = [result for result in results if result[1]]
    for program, why in wrong[:5]:
        text = program.source.splitlines()
        shown = "\n".join(f"{at + 1:4} {line}" for at, line in enumerate(text) if at > 4)
        print(f"--- {why}\n{shown}")
    stops = {}
    for program, _ in results:
        if program.stop:
            stops[program.stop[0]] = stops.get(program.stop[0], 0) + 1
    for message, times in sorted(stops.items(), key=lambda pair: -pair[1]):
        print(f"{times:5} {message}")
    print(f"{len(results) - len(wrong)} right, {len(wrong)} wrong")
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
