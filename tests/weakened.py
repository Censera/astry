"""Tests the memory safety test: it removes one rule of the compiler at a time.

usage: python3 -I tests/weakened.py <compiler> [seed] [programs] [part of a name...]

Each weakened compiler accepts programs that the real one refuses. Random programs must find
a memory mistake with it. Otherwise the test is blind for this rule. Rules that do not protect
memory are not in the list.
"""

import importlib.util
import os
import random
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

PROJECT = Path(__file__).resolve().parent.parent
OWNED, LOANS = "src/check/owned.ay", "src/check/loans.ay"
SET = "src/check/initialized.ay"
MOVES = "            Reach::Held | Reach::Pointed -> {\n                self^.program.uses"


HOLLOW = "    pri fn report_hollow(self ^Owners, gone Gone) {\n"
NEVER_HOLLOW = (OWNED, HOLLOW, HOLLOW + "        if gone.path.len() > 0 { return }\n")


def moves(reach):
    return OWNED, MOVES, MOVES.replace("Reach::Pointed ->", f"Reach::Pointed | Reach::{reach} ->")


def silent(kind):
    start = "    pri fn report_broken(self ^Owners, loan Loan, position Position) {\n"
    skip = f"        match loan.broken {{ Broken::{kind} -> {{ return }}, _ -> {{ }} }}\n"
    return start, start + skip


RULES = {
    "changed while a pointer is in use": (
        OWNED, "        if self^.errors.has(self^.unit, at) { return }\n",
        "        if not is_drop or self^.errors.has(self^.unit, at) { return }\n"),
    "changed by a drop": (
        OWNED, "        if self^.errors.has(self^.unit, at) { return }\n",
        "        if self^.errors.has(self^.unit, at) or is_drop { return }\n"),
    "pointer to an ended variable": (
        OWNED, *silent("Ended")),
    "read while a pointer can change it": (OWNED, *silent("Read(_)")),
    "used after it was handed on": (
        OWNED, "(self ^Owners, name str, position Position, at Position) {\n",
        "(self ^Owners, name str, position Position, at Position) {\n"
        "        if name.len() > 0 { return }\n"),
    "returned pointer to a variable": (
        OWNED, "        let help = \"\"\n        if root < self.first_global() {\n",
        "        let help = \"\"\n        if root < self.first_global() { return true }\n"
        "        if root < self.first_global() {\n"),
    "returned pointer to a value outside functions": (
        OWNED, "        } else if root < self.first_origin() {\n            message",
        "        } else if root < self.first_origin() {\n"
        "            if message.len() > 0 { return true }\n            message"),
    "returned pointer not named after from": (
        OWNED, "            for source in function.signature.sources {\n",
        "            if message.len() > 0 { return true }\n"
        "            for source in function.signature.sources {\n"),
    "empty place behind a pointer at the end": NEVER_HOLLOW,
    "item of a temporary array": (
        OWNED, "if self.is_item(at) and self.drops(self.ty_of(at)) {",
        "if self.is_item(at) and self.drops(self.ty_of(at)) and place.path.len() > 999 {"),
    "hands on a lent parameter": moves("Lent"),
    "hands on what can only be read": (*moves("ReadOnly"), *NEVER_HOLLOW),
    "hands on through any pointer": (*moves("Unsure"), *NEVER_HOLLOW),
    "hands on the variable of a loop": moves("Looped"),
    "hands on an item": moves("Item"),
    "only one round of a loop": (
        OWNED, "            if size_of(self^.state) <= size { break }\n",
        "            if size_of(self^.state) >= size or size == 0 { break }\n"),
    "calls to C change nothing": (
        OWNED, "calls = offered.copy()", "calls = <>"),
    "calls change nothing outside functions": (
        OWNED, "                self.touch(loans, holder, next.writes, broken)\n",
        "                if at_drop(changed) { self.touch(loans, holder, next.writes, broken) }\n"),
    "effects only of the called function": (
        OWNED, "        while o.spreads() { }\n", ""),
    "calls through a function value change nothing": (
        OWNED, "Effects { <>, self^.program.given_to(shape) }", "Effects { <>, <> }"),
    "pointers from calls through a function value": (
        OWNED, "                    Maybe::Some(shape) -> {\n"
        "                        for source in",
        "                    Maybe::Some(shape) -> if at == 0 {\n"
        "                        for source in"),
    "values in the same expression": (
        OWNED, "        if not is_held { return }\n",
        "        if not is_held or at > 0 { return }\n"),
    "waiting pointers are never handed on": (
        LOANS, "if loans^.<i>.waits and not is_handed", "if loans^.<i>.waits"),
    "a change of the whole reaches its parts": (
        LOANS, "    starts_with(first, second) or starts_with(second, first)",
        "    starts_with(first, second)"),
    "a change of a part reaches the whole": (
        LOANS, "    starts_with(first, second) or starts_with(second, first)",
        "    starts_with(second, first)"),
    "only the last arm of a match": (
        OWNED, "            after = joined(after, self^.state)\n",
        "            after = self^.state\n"),
    "handed on in one of two branches": (
        OWNED, "        if is_new { gone.push(next.copy()) }\n    }\n    State { true",
        "        if is_new and next.path.len() > 999 { gone.push(next.copy()) }\n    }\n"
        "    State { true"),
    "pointers from one of two branches": (
        LOANS, "        if is_new { first.push(next.copy()) }\n",
        "        if is_new and next.path.len() > 999 { first.push(next.copy()) }\n"),
    "read before it has a value": (
        SET, "        self^.errors.add_problem(\n            self^.unit, Problem::new(position, message)"
        ".with_why(reasons::NO_VALUE)\n        )\n",
        "        if message == name { self^.errors.add(self^.unit, position, message) }\n"),
    "a checked pointer after a loop changed it": (
        SET, "    pri fn forget_changes(self ^Flow, body usize) {\n",
        "    pri fn forget_changes(self ^Flow, body usize) {\n        if body > 0 { return }\n"),
    "a checked value after a call changed it": (
        SET, "if self.can_change_through(at) { self.spot(place) } else { no_spot() }",
        "if self.can_change_through(at) and place == at { self.spot(place) } else "
        "{ no_spot() }"),
    "a checked value behind a pointer that was passed on": (
        SET, "if self.can_change_through(at) and not self^.is_looked_at.<at> {",
        "if self.can_change_through(at) and local == at and not self^.is_looked_at.<at> {"),
    "a pointer checked in only one of two branches": (
        SET, "        if has_spot(second.present, next) { present.push(next.copy()) }",
        "        present.push(next.copy())"),
    "a value lent to a lambda": (
        "src/check/check.ay", "c^.lent.<local> = ty != FAILED and not keeps and owns(c, ty, <>)",
        "c^.lent.<local> = ty == FAILED and owns(c, ty, <>)"),
    "a function replaced during its own call": (
        OWNED,
        "        if self.has_broken(holder) { self^.program.uses.<callee>.is_shared = true }\n", ""),
    "a drop in a lambda that ends": (
        OWNED, "    o.has_kept_drops = o.keeps_drops()\n", ""),
    "outside variables of a lent lambda": (
        OWNED, "                types.push(self.ty_of(value))\n                self.look(value)\n"
        "                self.hold_value(value)\n",
        "                types.push(self.ty_of(value))\n                self.look(value)\n"),
    "a lent lambda that is copied": (
        "src/check/check.ay", "        if c.is_lent_function(place) {\n            return c.fail_with(",
        "        if place == FAILED {\n            return c.fail_with("),
    "a lambda that runs again before it ends": (
        "src/check/check.ay", "        if takes_function and c^.changed.<hidden> {",
        "        if takes_function and hidden == FAILED {"),
    "a pointer in a kept lambda": (
        "src/check/check.ay", "    if c.may_point(ty) {\n        _ = c.fail_with(\n            position, start",
        "    if ty == FAILED {\n        _ = c.fail_with(\n            position, start"),
    "a value in only one of two branches": (
        SET, "        match find(first.missing, next.local) {\n"
        "            Maybe::Nothing -> missing.push(next.copy()),\n",
        "        match find(first.missing, next.local) {\n            Maybe::Nothing -> { },\n"),
}
EXTRA = {
    "calls change nothing outside functions":
        "\nfn at_drop(broken Broken) bool {\n    match broken {\n"
        "        Broken::Dropped(_) -> true,\n        _ -> false\n    }\n}\n",
}
EXAMPLES = {
    "calls to C change nothing":
        "fn display(s str) { poke() show(s) }\n"
        "fn main() { H = \"a\" .. G[0] display(H) }\n",
    "a change of a part reaches the whole":
        "fn main() { let x = make(1) let p = part(&x) x.parts = <> show(p^) }\n",
    "returned pointer to a variable":
        "fn f(x ^Item) ^str { let y = make(2) part(&y) }\n"
        "fn main() { let x = make(1) let p = f(&x) show(p^) }\n",
    "returned pointer to a value outside functions":
        "fn f(x ^Item) ^str { &H }\n"
        "fn main() { let x = make(1) H = \"a\" .. G[0] let p = f(&x) late(p^) }\n",
    "returned pointer not named after from":
        "fn f(a ^Item, b ^Item) ^str from a { part(b) }\n"
        "fn main() { let x = make(1) let y = make(2) let p = f(&x, &y) y = make(9) show(p^) }\n",
    "pointers from calls through a function value":
        "fn main() { let x = make(1) let f = part let p = f(&x) x = make(9) show(p^) }\n",
    "a checked pointer after a loop changed it":
        "fn main() { let x = make(1) let p ?^Item = &x "
        "for i in 0..3 { show(p^.name) p = None } }\n",
    "a checked value after a call changed it":
        "fn main() { let h = Hook { shrink, 1 } "
        "if h.go != None { clear(&h); (h.go)() } }\n",
    "a checked value behind a pointer that was passed on":
        "fn f(h ^Hook) { if h^.go != None { clear(h); (h^.go)() } }\n"
        "fn main() { let h = Hook { shrink, 1 } f(&h) }\n",
    "a pointer checked in only one of two branches":
        "fn main() { let x = make(1) let p ?^Item = None if x.size() == 2 { } else { p = &x } "
        "if x.size() == 3 { p = &x } show(p^.name) }\n",
    "a value lent to a lambda":
        "fn f(g fn(Item)) { let x = make(1) g(x) show(x.name) }\n"
        "fn main() { f(x |-> eat(x)) }\n",
    "a function replaced during its own call":
        "let hooked Hook = Hook { shrink, 1 }\n"
        "fn main() { let s = \"a\" .. H hooked = Hook { () |-> { hooked = Hook { None, 1 } "
        "show(s) }, 1 } if hooked.go != None { let h = &hooked (h^.go)() } }\n",
    "a drop in a lambda that ends":
        "struct Loud { name str } let rows str<> = <> "
        "apply Loud { fn drop(self ^Loud) { rows = <> } }\n"
        "fn main() { rows = <\"a\" .. G[0]> let l = Loud { \"n\" .. G[0] } "
        "let f = () |-> show(l.name) let p ^const str = &rows.<0> "
        "f = () |-> show(\"b\") show(p^) }\n",
    "outside variables of a lent lambda":
        "fn main() { let s = \"a\" .. H let p = &s run(H, () |-> { s = \"b\" .. H }) show(p^) }\n",
    "a lent lambda that is copied":
        "fn keep(f fn()) Hook { Hook { f.copy(), 1 } }\n"
        "fn hooked() Hook { let s = make(1) keep(() |-> show(s.name)) }\n"
        "fn main() { let h = hooked() shrink() if h.go != None { (h.go)() } }\n",
    "a lambda that runs again before it ends":
        "fn high(f fn(fn())) { f(() |-> f(() |-> { })) }\n"
        "fn main() { let s = <\"a\" .. H> "
        "high(f |-> { let p ^const str = &s.<0> f() show(p^) s = <\"b\" .. H> }) }\n",
    "a pointer in a kept lambda":
        "fn hooked(p ^str) Hook { Hook { () |-> show(p^), 1 } }\n"
        "fn main() { let s = \"a\" .. H let h = hooked(&s) s = \"b\" .. H "
        "if h.go != None { (h.go)() } }\n",
    "returned pointer to a value outside functions":
        "fn f() ^const str { &H }\n"
        "fn main() { _ = global(1) let p = f() shrink() show(p^) }\n",
    "calls to C change nothing":
        "let rows str<> = <> out fn emptied() { rows = <> }\n"
        "fn main() { rows = <\"a\" .. H> let p ^const str = &rows.<0> let done i32 = 0 "
        "_ = pthread_once(&done, emptied) show(p^) }\n",
    "a change of a part reaches the whole":
        "fn f(p ^str<>, q ^const Item) { let r = &q^.parts.<0> p^ = <> show(r^) }\n"
        "fn main() { let x = make(1) f(&x.parts, &x) }\n",
    "only the last arm of a match":
        "fn main() { let x = make(1) match x.size() { 2 -> eat(x), _ -> { } } show(x.name) }\n",
}


def load_test():
    spec = importlib.util.spec_from_file_location("safety", PROJECT / "tests/memory_safety.py")
    sys.dont_write_bytecode = True
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def weakened_compiler(compiler, folder, name):
    for part in ("src", "std"):
        shutil.copytree(PROJECT / part, folder / part)
    shutil.copy(PROJECT / "astry.toml", folder)
    changes = RULES[name]
    for at in range(0, len(changes), 3):
        file, old, new = changes[at:at + 3]
        text = (folder / file).read_text()
        if text.count(old) != 1:
            raise RuntimeError(f"the place in {file} is there {text.count(old)} times")
        (folder / file).write_text(text.replace(old, new) + EXTRA.get(name, ""))
    built = subprocess.run(
        [compiler, "build", "--release", "-o", "weak"], cwd=folder, capture_output=True, text=True
    )
    if built.returncode:
        raise RuntimeError(f"does not build\n{built.stderr[:900]}")
    return str(folder / "weak")


def result_of(job):
    safety, compiler, base, at, name, seed, count = job
    folder = base / f"rule{at}"
    folder.mkdir()
    try:
        weak = weakened_compiler(compiler, folder, name)
        used = 0
        for number in range(count):
            place = folder / f"program{number}"
            place.mkdir()
            try:
                r = random.Random(f"{seed}/{number}")
                files = safety.random_program(weak, place, r)
                if safety.is_accepted(compiler, place, files["main.ay"]):
                    continue
                used += 1
                why = safety.mistake_in(weak, place, True)
            except (safety.Endless, subprocess.TimeoutExpired):
                why = ""
            except RuntimeError as error:
                why = str(error)
            if why:
                line = next((x for x in why.splitlines() if "Sanitizer" in x), why.splitlines()[0])
                return name, f"program {number + 1}: {line.split('==')[-1].strip()[:80]}"
            shutil.rmtree(place)
        if name in EXAMPLES:
            place = folder / "example"
            place.mkdir()
            (place / "main.ay").write_text(safety.START + EXAMPLES[name])
            is_refused = safety.run([compiler, "check", "main.ay"], place).returncode == 1
            if is_refused and safety.mistake_in(weak, place, True):
                return name, f"found by its example, {used} random programs used the hole"
        return name, f"NOT FOUND, {used} of {count} programs used the hole"
    except RuntimeError as error:
        return name, f"BROKEN, {error}"
    finally:
        shutil.rmtree(folder)


def main():
    compiler = str(Path(sys.argv[1]).resolve())
    seed = sys.argv[2] if len(sys.argv) > 2 else str(random.randrange(10**9))
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 60
    parts = sys.argv[4:]
    names = [name for name in RULES if not parts or any(part in name for part in parts)]
    safety = load_test()
    print(f"seed {seed}, {len(names)} rules, up to {count} programs each", flush=True)
    wrong = 0
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)
        jobs = [(safety, compiler, base, at, name, seed, count) for at, name in enumerate(names)]
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            for name, found in pool.map(result_of, jobs):
                wrong += found.startswith(("NOT", "BROKEN"))
                print(f"{name:48}{found}", flush=True)
    print(f"{len(names) - wrong} found, {wrong} not found")
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
