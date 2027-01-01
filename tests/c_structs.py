"""Sends random structs to real C code and back, and compares every field.

usage: python3 -I tests/c_structs.py <compiler> [seed] [programs]
"""

import os
import random
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

NUMBERS = {
    "i8": "int8_t", "i16": "int16_t", "i32": "int32_t", "i64": "int64_t", "isize": "ptrdiff_t",
    "u8": "uint8_t", "u16": "uint16_t", "u32": "uint32_t", "u64": "uint64_t", "usize": "size_t",
    "f32": "float", "f64": "double", "bool": "bool", "raw ^u8": "uint8_t *",
}
BITS = {"isize": 64, "usize": 64, **{f"{kind}{n}": n for kind in "iu" for n in (8, 16, 32, 64)}}

FLOATS = {"F1": ["f64", "f64"], "F2": ["f32", "f32", "f32"]}
INTEGERS = {"I1": ["i64", "u8"], "I2": ["u16", "f32", "f64"], "I3": ["f64", "i32"]}


class Writer:
    def __init__(self, seed):
        self.r = random.Random(seed)
        self.structs = {}
        self.astry = []
        self.c = ["#include <stdbool.h>", "#include <stddef.h>", "#include <stdint.h>"]
        self.body = []

    def field(self):
        kind = self.r.random()
        if self.structs and kind < 0.15:
            return self.r.choice(list(self.structs))
        if kind < 0.3:
            inner = self.r.choice([*list(NUMBERS)[:-1], *self.structs])
            return inner, self.r.randint(1, 4)
        if kind < 0.6:
            return self.r.choice(["f32", "f64"])
        return self.r.choice(list(NUMBERS))

    def structure(self, name, fields):
        written = []
        in_c = []
        for at, ty in enumerate(fields):
            if isinstance(ty, tuple):
                written.append(f"f{at} {ty[0]}[{ty[1]}]")
                in_c.append(f"{NUMBERS.get(ty[0], ty[0])} f{at}[{ty[1]}];")
            else:
                written.append(f"f{at} {ty}")
                in_c.append(f"{NUMBERS.get(ty, ty)} f{at};")
        self.structs[name] = fields
        self.astry.append(f"ext struct {name} {{ {', '.join(written)} }}")
        self.astry.append(f"ext fn size_{name}() usize")
        self.c.append(f"typedef struct {{ {' '.join(in_c)} }} {name};")
        self.c.append(f"size_t size_{name}(void) {{ return sizeof({name}); }}")
        self.body.append(
            f'if {name}::size != size_{name}() {{ println("{name} has another size") }}'
        )

    def value(self, ty):
        if isinstance(ty, tuple):
            return [self.value(ty[0]) for _ in range(ty[1])]
        if ty in self.structs:
            return [self.value(field) for field in self.structs[ty]]
        if ty == "bool":
            return self.r.random() < 0.5
        if ty == "raw ^u8":
            return None
        if ty in ("f32", "f64"):
            return self.r.randint(-(1 << 20), 1 << 20) / 8
        bits = BITS[ty]
        low = 1 - (1 << bits - 1) if ty[0] == "i" else 0
        return self.r.randint(low, low + (1 << bits) - 2)

    def in_astry(self, ty, value):
        if isinstance(ty, tuple):
            return f"[{', '.join(self.in_astry(ty[0], item) for item in value)}]"
        if ty in self.structs:
            pairs = zip(self.structs[ty], value)
            return f"{ty} {{ {', '.join(self.in_astry(*pair) for pair in pairs)} }}"
        return str(value) if value is None or not isinstance(value, bool) else str(value).lower()

    def in_c(self, ty, value):
        if isinstance(ty, tuple):
            return f"{{ {', '.join(self.in_c(ty[0], item) for item in value)} }}"
        if ty in self.structs:
            pairs = zip(self.structs[ty], value)
            return f"{{ {', '.join(self.in_c(*pair) for pair in pairs)} }}"
        if value is None:
            return "0"
        if isinstance(value, bool):
            return str(value).lower()
        ending = {"f32": "f", "f64": "", "u64": "ull", "usize": "ull", "i64": "ll", "isize": "ll"}
        return f"{value}{ending.get(ty, '')}"

    def leaves(self, path, ty, value):
        if isinstance(ty, tuple):
            for at, item in enumerate(value):
                yield from self.leaves(f"{path}[{at}]", ty[0], item)
        elif ty in self.structs:
            for at, (field, item) in enumerate(zip(self.structs[ty], value)):
                yield from self.leaves(f"{path}.f{at}", field, item)
        else:
            yield path, ty, value

    def function(self, number):
        name = f"call{number}"
        types = [*NUMBERS, *(list(self.structs) * 5)]
        pool = self.r.choice([types, types, ["f32", "f64", *FLOATS], ["i32", "u64", *INTEGERS]])
        parameters = [self.r.choice(pool) for _ in range(self.r.randint(1, 12))]
        values = [self.value(ty) for ty in parameters]
        result = self.r.choice(types)
        back = self.value(result)
        changed = self.r.choice(list(self.structs))
        first, second = self.value(changed), self.value(changed)

        checks = [f"if (p->{path[1:]} != {self.in_c(ty, item)}) wrong += 1;"
                  for path, ty, item in self.leaves("", changed, first)]
        for at, (ty, value) in enumerate(zip(parameters, values)):
            checks += [f"if ({path} != {self.in_c(kind, item)}) wrong += 1;"
                       for path, kind, item in self.leaves(f"a{at}", ty, value)]
        in_c = [f"{NUMBERS.get(ty, ty)} a{at}" for at, ty in enumerate(parameters)]
        place = self.r.randint(0, len(in_c))
        in_c.insert(place, f"{changed} *p")
        self.c.append(
            f"static int {name}_wrong;\nint {name}_mistakes(void) {{ return {name}_wrong; }}\n"
            f"{NUMBERS.get(result, result)} {name}({', '.join(in_c)}) {{\n    int wrong = 0;\n    "
            + "\n    ".join(checks)
            + f"\n    *p = ({changed}) {self.in_c(changed, second)};\n    {name}_wrong = wrong;\n"
            f"    {NUMBERS.get(result, result)} back = {self.in_c(result, back)};\n"
            "    return back;\n}"
        )
        is_raw = self.r.random() < 0.5
        written = [f"a{at} {ty}" for at, ty in enumerate(parameters)]
        written.insert(place, f"p {'raw ' if is_raw else ''}^{changed}")
        self.astry.append(f"ext fn {name}({', '.join(written)}) {result}")
        self.astry.append(f"ext fn {name}_mistakes() i32")
        given = []
        lines = [f"let changed = {self.in_astry(changed, first)}"]
        for at, (ty, value) in enumerate(zip(parameters, values)):
            lines.append(f"let a{at} {ty} = {self.in_astry(ty, value)}")
            given.append(f"a{at}")
        given.insert(place, f"(&changed) as raw ^{changed}" if is_raw else "&changed")
        call = f"{name}({', '.join(given)})"
        needs_unsafe = is_raw or "raw ^u8" in parameters
        lines.append(f"let back = unsafe {{ {call} }}" if needs_unsafe else f"let back = {call}")
        lines.append(f'if {name}_mistakes() != 0 {{ println("{name}: C got wrong values") }}')
        for path, ty, item in [*self.leaves("back", result, back),
                               *self.leaves("changed", changed, second)]:
            lines.append(f'if {path} != {self.in_astry(ty, item)} {{ println("{name}: {path}") }}')
        lines.append(f"back{number}()")
        self.callback(number, types, pool)
        self.astry.append(f"fn try{number}() {{\n    " + "\n    ".join(lines) + "\n}")
        self.body.append(f"try{number}()")

    def callback(self, number, types, pool):
        name = f"offer{number}"
        parameters = [self.r.choice(pool) for _ in range(self.r.randint(0, 12))]
        values = [self.value(ty) for ty in parameters]
        result = self.r.choice(types)
        back = self.value(result)
        written = ", ".join(f"a{at} {ty}" for at, ty in enumerate(parameters))
        lines = [f'if {path} != {self.in_astry(kind, item)} {{ println("{name}: {path}") }}'
                 for at, (ty, value) in enumerate(zip(parameters, values))
                 for path, kind, item in self.leaves(f"a{at}", ty, value)]
        lines += [f"let back {result} = {self.in_astry(result, back)}", "back"]
        self.astry.append(
            f"out fn {name}({written}) {result} {{\n    " + "\n    ".join(lines) + "\n}"
        )
        in_c = NUMBERS.get(result, result)
        types_in_c = ", ".join(NUMBERS.get(ty, ty) for ty in parameters) or "void"
        given = [f"{NUMBERS.get(ty, ty)} a{at} = {self.in_c(ty, value)};"
                 for at, (ty, value) in enumerate(zip(parameters, values))]
        checks = [f"if ({path} != {self.in_c(kind, item)}) wrong += 1;"
                  for path, kind, item in self.leaves("back", result, back)]
        names = ", ".join(f"a{at}" for at in range(len(parameters)))
        self.c.append(
            f"{in_c} {name}({types_in_c});\n"
            f"int ask{number}({in_c} (*call)({types_in_c})) {{\n    int wrong = 0;\n    "
            + "\n    ".join([*given, f"{in_c} back = call({names});", *checks])
            + f"\n    return call == {name} ? wrong : -1;\n}}\n"
            f"void *find{number}(void) {{ return (void *){name}; }}"
        )
        self.astry.append(f"type Offer{number} = raw fn({written}) {result}")
        self.astry.append(f"ext fn ask{number}(call Offer{number}) i32")
        self.astry.append(f"ext fn find{number}() Offer{number}")
        lines = [f"let a{at} {ty} = {self.in_astry(ty, value)}"
                 for at, (ty, value) in enumerate(zip(parameters, values))]
        lines += [
            f'if ask{number}({name}) != 0 {{ println("{name}: C got wrong values") }}',
            f"let found = find{number}()", f"let back = unsafe {{ found({names}) }}",
        ]
        lines += [f'if {path} != {self.in_astry(ty, item)} {{ println("{name} again: {path}") }}'
                  for path, ty, item in self.leaves("back", result, back)]
        self.astry.append(f"fn back{number}() {{\n    " + "\n    ".join(lines) + "\n}")

    def program(self):
        for name, fields in {**FLOATS, **INTEGERS}.items():
            self.structure(name, fields)
        for number in range(self.r.randint(2, 7)):
            count = self.r.choice([1, 1, 2, 2, 3, 4, 6])
            self.structure(f"S{number}", [self.field() for _ in range(count)])
        for number in range(12):
            self.function(number)
        main = "fn main() {\n    " + "\n    ".join(self.body) + '\n    println("done")\n}\n'
        return "\n".join([*self.astry, main]), "\n".join([*self.c, ""])


def attempt(compiler, seed):
    astry, c = Writer(seed).program()
    with tempfile.TemporaryDirectory() as start:
        folder = Path(start)
        (folder / "main.ay").write_text(astry)
        (folder / "lib.c").write_text(c)
        (folder / "astry.toml").write_text(
            'name = "a"\nmain = "main.ay"\n[libraries]\nlib = "lib.a"\n'
        )
        for words in (["clang", "-O1", "-w", "-c", "lib.c", "-o", "lib.o"],
                      ["ar", "rcs", "lib.a", "lib.o"]):
            subprocess.run(words, cwd=folder, check=True, timeout=60)
        for mode in ([], ["--release"]):
            done = subprocess.run([compiler, "run", *mode], cwd=folder, capture_output=True,
                                  text=True, timeout=60)
            if (done.returncode, done.stdout) != (0, "done\n"):
                return f"--- seed {seed} {mode}\n{done.stdout}{done.stderr}"
    return ""


def main():
    compiler = str(Path(sys.argv[1]).resolve())
    seed = int(sys.argv[2]) if len(sys.argv) > 2 else random.randrange(1 << 32)
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 100
    print(f"seed {seed}, {count} programs")
    with ThreadPoolExecutor(os.cpu_count()) as pool:
        answers = pool.map(lambda at: attempt(compiler, seed * 1000 + at), range(count))
        mistakes = [answer for answer in answers if answer]
    for mistake in mistakes[:3]:
        print(mistake[:3000])
    print(f"{count - len(mistakes)} right, {len(mistakes)} wrong")
    sys.exit(1 if mistakes else 0)


main()
