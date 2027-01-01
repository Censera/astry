"""Compares what random programs print with answers that Python calculates.

usage: python3 -I tests/results.py <compiler> [seed] [programs]
"""

import math
import os
import random
import struct
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from pathlib import Path

WHOLE = {f"{kind}{bits}": (kind, bits) for kind in "iu" for bits in (8, 16, 32, 64)}
FLOATS = ["f32", "f64"]
MODES = ["", "", "wrap", "saturate", "checked", "trusted"]


class Stops(Exception):
    """The program stops here in debug, or Python does not model the value."""


class Overflows(Exception):
    """The value does not fit, and no mode says what to do."""


def limits(ty):
    kind, bits = WHOLE[ty]
    return (-(1 << bits - 1), (1 << bits - 1) - 1) if kind == "i" else (0, (1 << bits) - 1)


def wrapped(value, ty):
    kind, bits = WHOLE[ty]
    value &= (1 << bits) - 1
    return value - (1 << bits) if kind == "i" and value >> bits - 1 else value


def fitted(value, ty, mode):
    low, high = limits(ty)
    if low <= value <= high:
        return value
    if mode == "saturate":
        return max(low, min(high, value))
    if mode == "wrap":
        return wrapped(value, ty)
    raise Overflows


def rounded(value, ty):
    if not math.isfinite(value):
        raise Stops
    if ty == "f64":
        return value
    try:
        value = struct.unpack("f", struct.pack("f", value))[0]
    except OverflowError:
        raise Stops from None
    if not math.isfinite(value):
        raise Stops
    return value


def calculated(operator, a, b, ty, mode):
    if ty in FLOATS:
        if operator == "/" and b == 0 or operator == "%":
            raise Stops
        done = {"+": lambda: a + b, "-": lambda: a - b, "*": lambda: a * b, "/": lambda: a / b}
        return rounded(done[operator](), ty)
    if operator in "/%":
        if b == 0:
            raise Stops
        quotient = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
        if operator == "/":
            return fitted(quotient, ty, mode)
        if quotient > limits(ty)[1]:
            fitted(quotient, ty, mode)
            return 0
        return a - quotient * b
    done = {"+": a + b, "-": a - b, "*": a * b}
    return fitted(done[operator], ty, mode)


class Expression:
    """A random expression as text, and as a Python function of the parameters."""

    def __init__(self, r, types):
        self.r = r
        self.types = types
        self.runs_all = False

    def make(self, ty, depth, mode):
        r = self.r
        same = [name for name, other in self.types.items() if other == ty]
        if depth == 0 or r.random() < 0.12:
            return self.leaf(ty, same)
        forms = [self.binary, self.binary, self.binary, self.choice, self.cast, self.mode]
        if ty in WHOLE:
            forms += [self.shift, self.bits]
        if ty in FLOATS or WHOLE[ty][0] == "i":
            forms.append(self.negative)
        return r.choice(forms)(ty, depth - 1, mode)

    def leaf(self, ty, same):
        if same:
            name = self.r.choice(same)
            return name, lambda values: values[name]
        value = self.r.randint(1, 100)
        if ty in FLOATS:
            return f"same_{ty}({value}.5)", lambda values: value + 0.5
        return f"same_{ty}({value})", lambda values: value

    def binary(self, ty, depth, mode):
        operator = self.r.choice("+-*/" if ty in FLOATS else "+-*/%")
        a, first = self.make(ty, depth, mode)
        b, second = self.make(ty, depth, mode)

        def work(values):
            left = first(values)
            return calculated(operator, left, second(values), ty, mode)

        return f"({a} {operator} {b})", work

    def negative(self, ty, depth, mode):
        a, value = self.make(ty, depth, mode)

        def work(values):
            result = -value(values)
            return result if ty in FLOATS else fitted(result, ty, mode)

        return f"(-{a})", work

    def bits(self, ty, depth, mode):
        operator = self.r.choice(["AND", "OR", "XOR"])
        a, first = self.make(ty, depth, mode)
        b, second = self.make(ty, depth, mode)

        def work(values):
            left, right = first(values), second(values)
            done = {"AND": left & right, "OR": left | right, "XOR": left ^ right}
            return done[operator]

        return f"({a} {operator} {b})", work

    def shift(self, ty, depth, mode):
        operator = self.r.choice(["SHL", "SHR"])
        a, value = self.make(ty, depth, mode)
        count_type = self.r.choice(["u8", "u16", "u32", "u64"])
        same = [name for name, other in self.types.items() if other == count_type]
        if not same:
            return a, value
        name = self.r.choice(same)
        size = WHOLE[ty][1]
        is_reduced = self.r.random() < 0.6

        def work(values):
            left = value(values)
            count = values[name]
            if count >= size and not is_reduced and mode != "wrap":
                raise Overflows
            count %= size
            return wrapped(left << count, ty) if operator == "SHL" else left >> count

        return f"({a} {operator} {f'({name} % {size})' if is_reduced else name})", work

    def cast(self, ty, depth, mode):
        if ty in FLOATS:
            return self.binary(ty, depth, mode)
        start = self.r.choice(list(WHOLE))
        a, value = self.make(start, depth, mode)

        def work(values):
            result = value(values)
            if mode not in ("wrap", "saturate") and wrapped(result, ty) != result:
                raise Stops
            return fitted(result, ty, mode)

        return f"({a} as {ty})", work

    def choice(self, ty, depth, mode):
        side = self.r.choice(sorted(set(self.types.values())))
        operator = self.r.choice(["<", "<=", ">", ">=", "==", "!="])
        a, first = self.make(side, min(depth, 1), mode)
        b, second = self.make(side, min(depth, 1), mode)
        yes, then = self.make(ty, depth, mode)
        no, otherwise = self.make(ty, depth, mode)

        def work(values):
            left, right = first(values), second(values)
            done = {
                "<": left < right, "<=": left <= right, ">": left > right,
                ">=": left >= right, "==": left == right, "!=": left != right,
            }
            if self.runs_all:
                then(values), otherwise(values)
            return (then if done[operator] else otherwise)(values)

        return f"(if {a} {operator} {b} {{ {yes} }} else {{ {no} }})", work

    def mode(self, ty, depth, _):
        mode = self.r.choice(MODES[2:])
        a, value = self.make(ty, depth, mode)
        text = f"{mode} {{ {a} }}"
        return f"(unsafe {{ {text} }})" if mode == "trusted" else f"({text})", value


def value_of(r, ty):
    if ty in FLOATS:
        return rounded(r.choice([0.0, 1.0, -1.5, 0.1, 3e10, -2.5e-7, r.uniform(-1000, 1000)]), ty)
    low, high = limits(ty)
    near = [low, low + 1, high, high - 1, 0, 1, 2, 3, 7, r.randint(0, 100), r.randint(low, high)]
    return max(low, min(high, r.choice(near)))


def written(value, ty):
    if ty in FLOATS:
        return f"({value!r} as {ty})" if "e" not in repr(value) else f"({value:.40f} as {ty})"
    if value == limits(ty)[0] and value < 0:
        return f"({value + 1} - 1)"
    return str(value)


def never_stops(expression, work, values):
    """A mistake with known values is an error, also where the program never gets."""
    expression.runs_all = True
    try:
        work(values)
        return True
    except (Overflows, Stops):
        return False
    finally:
        expression.runs_all = False


def arithmetic(r, release):
    functions, calls, answers, last = [], [], [], None
    for at in range(40):
        types = {name: r.choice([*WHOLE, *FLOATS]) for name in "abcd"}
        result = r.choice(list(types.values()))
        expression = Expression(r, types)
        text, work = expression.make(result, r.randint(2, 5), "")
        parameters = ", ".join(f"{name} {ty}" for name, ty in types.items())
        functions.append(f"fn work{at}({parameters}) {result} {{ {text} }}")
        for _ in range(12):
            values = {name: value_of(r, ty) for name, ty in types.items()}
            given = ", ".join(written(values[name], ty) for name, ty in types.items())
            call = f'print("{{}}\\n", work{at}({given}))'
            try:
                answers.append((result, work(values)))
                if r.random() < 0.4 and never_stops(expression, work, values):
                    given = " ".join(
                        f"let {name} {ty} = {written(values[name], ty)}"
                        for name, ty in types.items()
                    )
                    call = f"known{len(functions)}()"
                    functions.append(f'fn {call} {{ {given} print("{{}}\\n", {text}) }}')
                calls.append(call)
            except Overflows:
                if not (release and "trusted" in text):
                    last = call
            except Stops:
                pass
    if last:
        calls.append(last)
    same = [f"fn same_{ty}(x {ty}) {ty} {{ x }}" for ty in [*WHOLE, *FLOATS]]
    lines = [*same, *functions, "fn main() {", *calls, "}"]
    return "\n".join(lines), answers, 101 if last else 0


def memory(r, _):
    lines, answers = [], []
    lists, texts, count = {"v0": [1, 2, 3]}, {"s0": "a"}, 1

    def show(expression, value):
        lines.append(f'print("{{}}\\n", {expression})')
        answers.append(("text", str(value)))

    for _ in range(400):
        name, text = r.choice(list(lists)), r.choice(list(texts))
        items, number = lists[name], r.randint(-99, 99)
        form = r.randrange(15)
        if form == 0:
            lists[f"v{count}"] = list(items)
            lines.append(f"let v{count} = {name}.copy()")
            count += 1
        elif form == 1:
            texts[f"s{count}"] = texts[text]
            lines.append(f"let s{count} = {text}.copy()")
            count += 1
        elif form in (2, 3, 4):
            items.append(number)
            lines.append(f"{name}.push({number})")
        elif form == 5 and items:
            show(f"{name}.pop()", items.pop())
        elif form == 6 and items:
            at = r.randrange(len(items))
            items[at] = number
            lines.append(f"{name}.<{at}> = {number}")
        elif form == 7 and items:
            at = r.randrange(len(items))
            show(f"{name}.<{at}>", items[at])
        elif form == 8:
            show(f"total({name})", sum(items))
        elif form == 9:
            items.sort()
            lines.append(f"sort(&{name})")
        elif form == 10 and len(texts[text]) < 200:
            texts[text] += f"{number}é" + texts[text][:0]
            lines.append(f'{text} = {text} .. {number}.to_str() .. "é"' if number >= 0
                         else f'{text} = {text} .. (0 - {-number}).to_str() .. "é"')
        elif form == 11:
            show(text, texts[text])
        elif form == 12:
            other = r.choice(list(texts))
            show(f"{text} == {other}", "true" if texts[text] == texts[other] else "false")
        elif form == 13:
            other = r.choice(list(lists))
            lists[name] = list(lists[other])
            lines.append(f"{name} = {other}.copy()")
        elif form == 14 and len(items) > 6:
            items.clear()
            lines.append(f"{name}.clear()")
    start = """fn total(v i32<>) i32 { let sum = 0 for x in v { sum += x } sum }
fn sort(v ^i32<>) {
    for i in 1..v^.len() {
        let at = i
        while at > 0 and v^.<at - 1> > v^.<at> {
            let held = v^.<at>
            v^.<at> = v^.<at - 1>
            v^.<at - 1> = held
            at -= 1
        }
    }
}
fn main() {
let v0 = <1, 2, 3>
let s0 = "a"
"""
    return start + "\n".join(lines) + "\n}\n", answers, 0


def placed(sign, body, usual, shape):
    fill, align, zeros, width = shape
    missing = max(0, width - len(sign) - len(body))
    if zeros:
        return sign + "0" * missing + body
    before = {"<": 0, ">": missing, "^": missing // 2}[align or usual]
    return fill * before + sign + body + fill * (missing - before)


def shortest(size, ty):
    digits = 0
    while rounded(float(f"{size:.{digits}e}"), ty) != size:
        digits += 1
    return f"{size:.{digits}e}"


def with_exponent(text, letter):
    digits, power = text.lower().split("e")
    return f"{digits}{letter}{int(power)}"


def plain(size, ty):
    if size and not 1e-4 <= size < 1e16:
        return with_exponent(shortest(size, ty), "e")
    text = format(Decimal(shortest(size, ty)), "f")
    return text if "." in text else text + ".0"


def body_of(size, ty, precision, kind):
    exact = Decimal(size)
    if kind in ("e", "E"):
        if precision is not None:
            if size == 0:
                return f"{exact:.{precision}f}{kind}0"
            return with_exponent(f"{exact:.{precision}e}", kind)
        if ty in FLOATS:
            return with_exponent(shortest(size, ty), kind)
        digits = str(size)
        rest = digits[1:].rstrip("0")
        return digits[0] + ("." + rest if rest else "") + f"{kind}{len(digits) - 1}"
    if ty in FLOATS:
        return plain(size, ty) if precision is None else f"{exact:.{precision}f}"
    return format(size, kind)


def shapes(r, _):
    lines, answers = [], []
    for _ in range(300):
        ty = r.choice(["str", *FLOATS, *FLOATS, *FLOATS, *WHOLE])
        is_number = ty != "str"
        fill, align = r.choice([(" ", ""), (" ", "<"), (" ", ">"), ("*", "^"), ("é", ">")])
        zeros = is_number and not align and r.random() < 0.4
        width = r.randint(1, 30) if align or zeros or r.random() < 0.4 else 0
        kind = r.choice(["", "", "e", "E"] if ty in FLOATS else ["", "x", "X", "o", "b", "e"])
        kind = kind if is_number else ""
        has_precision = ty in FLOATS or ty == "str" or kind == "e"
        precision = r.choice([None, 0, 1, 2, 5, 20]) if has_precision else None
        plus = is_number and r.random() < 0.3
        prefix = kind in ("x", "X", "o", "b") and r.random() < 0.5
        text = (fill if align and fill != " " else "") + align + "+" * plus + "#" * prefix
        text += "0" * zeros + (str(width) if width else "")
        text += ("" if precision is None else f".{precision}") + kind
        shape = fill, align, zeros, width
        if is_number:
            value = value_of(r, ty)
            is_negative = math.copysign(1, value) < 0
            if kind in ("x", "X", "o", "b"):
                value, is_negative = value % (1 << WHOLE[ty][1]), False
                given = f"({wrapped(value, ty)} as {ty})"
                if wrapped(value, ty) == limits(ty)[0]:
                    given = f"{ty}::min"
            else:
                given = written(value, ty) if ty in FLOATS else f"({value} as {ty})"
                if value == limits(ty)[0] if ty in WHOLE else False:
                    given = f"{ty}::min"
            sign = "-" if is_negative else "+" if plus else ""
            sign += "0" + kind.lower() if prefix else ""
            wanted = placed(sign, body_of(abs(value), ty, precision, kind), ">", shape)
        else:
            value = r.choice(["", "a", "é😀x", "some text"])
            given = f'"{value}"'
            wanted = placed("", value[:precision], "<", shape)
        lines.append(f'print("[{{:{text}}}]\\n", {given})')
        answers.append(("shape", f"[{wanted}]"))
    return "fn main() {\n" + "\n".join(lines) + "\n}\n", answers, 0


def is_right(ty, wanted, found):
    if ty in FLOATS:
        try:
            return rounded(float(found), ty) == wanted
        except (Stops, ValueError):
            return False
    return str(wanted) == found


def run(job):
    compiler, base, seed, at = job
    release = at % 2 == 1
    make = [arithmetic, arithmetic, memory, memory, shapes, shapes][at % 6]
    source, answers, code = make(random.Random(f"{seed}/{at}"), release)
    folder = base / str(at)
    folder.mkdir()
    (folder / "main.ay").write_text(source)
    command = [compiler, "build", "main.ay", "-o", "program", *["--release"] * release]
    built = subprocess.run(command, cwd=folder, capture_output=True, text=True, timeout=100)
    if built.returncode:
        return at, f"does not build\n{built.stderr[:600]}"
    done = subprocess.run(["./program"], cwd=folder, capture_output=True, text=True, timeout=60)
    found = done.stdout.splitlines()
    for line, ((ty, wanted), text) in enumerate(zip(answers, found)):
        if not is_right(ty, wanted, text):
            calls = source.split("fn main() {\n")[1].splitlines()
            return at, f"answer {line + 1}: wanted {wanted}, found {text}\n{calls[line]}"
    if len(found) != len(answers) or done.returncode != code:
        wanted = f"{len(answers)} answers and exit code {code}"
        return at, f"wanted {wanted}, found {len(found)} and {done.returncode}\n{done.stderr[:300]}"
    return at, ""


def main():
    compiler = str(Path(sys.argv[1]).resolve())
    seed = sys.argv[2] if len(sys.argv) > 2 else str(random.randrange(10**9))
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    print(f"seed {seed}, {count} programs")
    with tempfile.TemporaryDirectory() as folder:
        jobs = [(compiler, Path(folder), seed, at) for at in range(count)]
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            wrong = [(at, why) for at, why in pool.map(run, jobs) if why]
        for at, why in wrong[:5]:
            source = Path(folder, str(at), "main.ay").read_text()
            print(f"--- program {at}: {why}\n{source[:3000] if '-v' in sys.argv else ''}")
    print(f"{count - len(wrong)} right, {len(wrong)} wrong")
    sys.exit(bool(wrong))


main()
