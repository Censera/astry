"""Runs programs that the checker accepts with sanitizers, to find memory mistakes.

usage: python3 -I tests/memory_safety.py <compiler> [seed] [random programs]

It runs the saved programs, the test files, and random programs that use ownership in unusual
ways. AddressSanitizer finds wrong places, freed memory, and memory that is never freed.
MemorySanitizer finds values that are read before they are set. Programs with mistakes on
purpose come first, and must be caught.
"""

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
TRIES = 160
LONGEST = 40

START = '''struct Item { name str, parts str<> }
struct Pair { left Item, right Item }
struct Box { two Item[2], rows Item<><>, note str }
enum Slot { empty, full(Item), two { a str, b Item } }
apply Item {
    fn drop(self ^Item) { print("drop {}\\n", self^.name) }
    fn first(self ^Item) ^str { &self^.name }
    fn grow(self ^Item) { self^.parts.push("g" .. self^.name) }
    fn size(self ^const Item) usize { self^.parts.len() }
    operator +(a Item, b Item) Item { Item { a.name .. "+", b.parts.copy() } }
}
let G str[2] = ["ga", "gb"]
let H str = ""
fn make(n usize) Item { Item { "i" .. n.to_str(), <"p" .. n.to_str(), "q" .. n.to_str()> } }
fn pass(x own Item) Item { x }
fn look(x Item) usize { x.name.len() + x.parts.len() }
fn eat(x own Item) { print("eat {}\\n", x.name) }
fn eats(x own str) str { x .. "!" }
fn set(p ^str, s str) { p^ = s .. "+" .. p^ }
fn both(p ^Item, q ^const Item) { p^.parts.push(q^.name.copy()) p^.name = q^.name .. "b" }
fn pick(a ^const str, b ^const str) ^const str { if a^.len() > b^.len() { a } else { b } }
fn at(v ^Item<>, i usize) ^Item { while v^.len() <= i { v^.push(make(i)) } &v^.<i> }
fn part(p ^Item) ^str { if p^.parts.len() == 0 { p^.parts.push("z") } &p^.parts.<0> }
fn global(n usize) usize { G[n % 2] = "n" .. G[n % 2] H = H .. "h" H.len() }
fn shrink() { H = "" .. "s" G[0] = "" .. "r" }
fn show(s str) { print("{}\\n", s) }
ext fn pthread_once(done ^i32, call raw fn()) i32
ext fn called() { H = H .. "c" G[1] = "c" .. G[1] }
fn ends(s str, x own Item) { eat(x) show(s) }
fn late(s str) { shrink() show(s) }
fn run(s str, f fn()) { f() show(s) }
fn first_of(a ^Item, b ^const Item) ^str from a { &a^.name }
fn ignore(x own Item) { }
struct Hook { go ?fn(), n usize }
fn hook(n usize) Hook { Hook { if n % 2 == 0 { shrink } else { None }, n } }
fn clear(h ^Hook) { h^.go = None h^.n += 1 }
fn seen(h ^const Hook) { print("{}\\n", h^.n) }
fn maybe(a ^Item, n usize) ?^Item { if n % 2 == 0 { a } else { None } }
fn name_of(a ?^Item) ?^str { if a == None { return None } &a^.name }
struct Live { go fn(^Live), text str }
fn still(l ^Live) { l^.text = l^.text .. "l" }
fn poke() { let done i32 = 0 _ = pthread_once(&done, called) }
fn add(to ^String, s str) { to^.push("{}", s) to^.push("[{}]", s) }
fn left(a ^Item, b ^const Item) ^str from a { if b^.size() > 2 { a^.grow() } &a^.name }
fn items(n usize) Item<> { <make(n), make(n + 1)> }
fn box(n usize) Box {
    Box { [make(n), make(n + 1)], <<make(n), make(n)>, <make(n + 2), make(n + 3)>>, "x" .. "y" }
}
fn refill(p ^Item, x own Item) Item { let old = p^ p^ = x old }
fn unpack(b own Box) str { let kept = b.note b.note = "" b.two[0].name.copy() .. kept }
fn swap(a ^Item, b ^Item) { let t = a^ a^ = b^ b^ = t }
fn slot(n usize) Slot {
    if n % 3 == 0 {
        Slot::empty
    } else if n % 3 == 1 {
        Slot::full(make(n))
    } else {
        Slot::two { "s" .. n.to_str(), make(n) }
    }
}
'''
DROPS = 'print("drop {}\\n", self^.name)'
CHANGES = 'G[0] = "d" .. "e" H = H .. "d"'

CHOOSE = "fn choose(n usize, through ^Item, other ^Item, lent Item, kept own Item) ^str "
WORK = "fn work(n usize, lent Item, kept own Item, through ^Item, word ^const str) {\n"

CHOSEN = ("{ let @Item = {ownItem} let @ToText = choose({number}, through, &@Item, lent, "
          "{ownItem}) @Item = {ownItem} show(@ToText^) }")
END = '''
}
fn main() {
    let n usize = 0
    let lent = make(7)
    let through = make(8)
    let word = "w" .. "x"
    while n < 4 {
        work(n, lent, make(n + 5), &through, &word)
        print("{} {} {}\\n", G[0], H, through.name)
        n += 1
    }
}
'''

FREED = '''fn main() {
    unsafe {
        let p = alloc str<1>
        let p.<0> = "a" .. "b"
        let q = &p.<0>
        free p
        print("{}\\n", q^)
    }
}
'''

LEFT = "fn main() { unsafe { let p = alloc i32<1000> let p.<0> = 1 println(\"{}\", p.<0>) } }\n"
UNSET = "fn main() { unsafe { let p = alloc i32<2> println(\"{}\", p.<1>) free p } }\n"
OUTSIDE = "fn main() { unsafe { let p = alloc i32<2> let p.<2> = 1 free p } }\n"

FORMS = {
    "ownItem": ["make({number})", "{item}", "{item}", "{anyItem}.copy()", "pass({ownItem})",
                "Item { {ownText}, {ownTexts} }", "{Items}.pop()", "{ {step} {ownItem} }",
                "{ownItem} + {ownItem}", "{anyItem} + {anyItem}", "refill({toItem}, {ownItem})",
                "match {ownSlot} { Slot::full(@Item) -> @Item, _ -> {ownItem} }",
                "{ let @Item = {ownItem} {steps} @Item }", "items({number}).<{index}>",
                "box({number}).two[{index}]", "{ReadItem}^",
                "{ let @Item = #ToItem^ {steps} #ToItem^ = {ownItem} @Item }",
                "if {condition} { {ownItem} } else { {ownItem} }"],
    "ownText": ['"t" .. {number}.to_str()', "{text}", "{text}", "{anyText}.copy()",
                "{anyText} .. {anyText}", "eats({ownText})", "{ {step} {ownText} }",
                "{Str}.to_str()", "unpack({ownBox})", "{Texts}.pop()", "{ReadText}^",
                "if {condition} { {ownText} } else { {ownText} }"],
    "ownTexts": ["<{ownText}, {ownText}>", "{texts}", "{texts}.copy()", "{anyItem}.parts.copy()"],
    "ownItems": ["<{ownItem}, {ownItem}>", "{Items}", "{Items}.copy()", "{Box}.rows.pop()",
                 "{Box}.rows.<{index}>.copy()"],
    "ownBox": ["box({number})", "{Box}",
               "Box { [{ownItem}, {ownItem}], <{ownItems}, {ownItems}>, {ownText} }"],
    "ownArr": ["[{ownText}, {ownText}]", "{Arr}", "{Arr}.copy()"],
    "ownStr": ["String::new()", "{Str}"],
    "toStr": ["&{Str}", "{ToStr}"],
    "toSlot": ["&{Slot}", "{ToSlot}"],
    "ownSlot": ["slot({number})", "Slot::full({ownItem})", "Slot::two { {ownText}, {ownItem} }",
                "{Slot}"],
    "ownPair": ["Pair { {ownItem}, {ownItem} }", "{Pair}",
                "Pair { left = {ownItem}, right = {ownItem} }"],
    "toMaybe": ["{toItem}", "None", "{MaybeItem}", "maybe({toItem}, {number})",
                "maybe({toItem}, {number})"],
    "ownHook": ["hook({number})", "Hook { {doer}, 1 }", "Hook { None, 2 }", "{Hook}"],
    "toItem": ["&{item}", "{ToItem}", "{MaybeItem}", "at(&{Items}, {index})",
               "at(&{Box}.rows.<{index}>, {index})",
               "if {condition} { {toItem} } else { {toItem} }"],
    "toText": ["&{text}", "{ToText}", "{item}.first()", "part({toItem})",
               "left({toItem}, {readItem})", "{chosen}", "{Get}({toItem}, {readItem})",
               "{ {step} {toText} }"],
    "doer": ["shrink", "poke", "{Do}", "() |-> shrink()",
             "() |-> { let i = make(3); show(i.name); poke() }", "{Do}.copy()",
             "() |-> show({anyText})", "() |-> show({anyText})", "() |-> { {steps} }"],
    "eater": ["eat", "ignore", "{Eat}", "i |-> eat(i)", "_ |-> shrink()",
              "(i own Item) |-> { let j = i; show(j.name) }", "{Eat}.copy()",
              "i |-> { show({anyText}); eat(i) }", "i |-> { {steps} eat(i) }"],
    "getter": ["left", "first_of", "{Get}", "(a, b) |-> { show(b^.name); &a^.name }",
               "(a, _) |-> a^.first()", "(a, _) |-> part(a)", "{Get}.copy()",
               "(a, _) |-> { {steps} &a^.name }"],
    "chosen": ["choose({number}, {toItem}, {toItem}, {anyItem}, {ownItem})"],
    "readItem": ["&{anyItem}", "{ReadItem}", "{toItem}"],
    "readText": ["&{anyText}", "{ReadText}", "pick({readText}, {readText})", "{toText}"],
    "item": ["{Item}", "{Pair}.left", "{Pair}.right", "{Items}.<{index}>", "{ToItem}^",
             "{Box}.two[{index}]", "{Box}.rows.<{index}>.<0>"],
    "anyItem": ["{item}", "{ReadItem}^"],
    "text": ["{Text}", "{item}.name", "{item}.parts.<0>", "{Texts}.<{index}>", "{ToText}^", "H",
             "G[{index}]", "{Box}.note", "{Arr}[{index}]"],
    "anyText": ["{text}", "{anyItem}.name", "{ReadText}^", "{Str}", "{ToStr}^"],
    "texts": ["{Texts}", "{item}.parts"],
    "condition": ["{anyText}.len() > {number}", "global({number}) % 2 == 0",
                  "{anyItem}.size() > 2", "n % 2 == 0"],
    "number": [*"0123456789", "{Num}", "{Num}"],
    "index": ["0", "0", "1"],
    "leave": ["break", "continue", "return", "{ }"],
    "steps": ["{step}", "{step} {step}", "{step} {step} {step}"],
    "step": ["show({anyText})", "show({ownText})", "{item} = {ownItem}", "{text} = {ownText}",
             "{texts} = {ownTexts}", "{Items} = {ownItems}", "{Slot} = {ownSlot}",
             "{item} += {ownItem}", "{item} += {anyItem}",
             "{Pair} = {ownPair}", "{texts}.push({ownText})", "{Items}.push({ownItem})",
             "if {Items}.len() > 2 { _ = {Items}.pop() }", "shrink()",
             "_ = global({number})", "eat({ownItem})", "run({anyText}, {doer})", "run(H, {doer})",
             "run({anyText}, () |-> { {steps} })", "run(H, () |-> { {steps} })",
             "run(H, () |-> { {text} = {ownText} })", "run(H, () |-> { {item} = {ownItem} })",
             "{ let @Do = () |-> { show({anyText}) {step} } {step} @Do() {step} @Do() }",
             "{ let @Text = {ownText} let @Do = () |-> show(@Text) {step} "
             "for i in 0..3 { {Do} = @Do.copy() {step} } }",
             "{ let @Item = {ownItem} let @Do = () |-> show(@Item.name) {step} "
             "for i in 0..3 { {Do} = @Do.copy() {step} } }",
             "{ let @Item = {ownItem} let l = Live { l |-> { l^.go = still show(@Item.name) {step} "
             "show(@Item.name) }, {ownText} }; (l.go)(&l) {step}; (l.go)(&l) show(l.text) }",
             "{Do}()", "{Eat}({ownItem})", "{Do} = {doer}", "{Eat} = {eater}", "{Get} = {getter}",
             "{ let @Do = {doer} let @ReadText = {readText} @Do() show(@ReadText^) {step} }",
             "{ let @Eat = {eater} let @Item = {ownItem} @Eat(@Item) {steps} }",
             "{ let @Item = {ownItem} let @Get = {getter} let @ToText = @Get(&@Item, {readItem}) "
             "{step} show(@ToText^) {step} }",
             "_ = {ownItem}", "_ = {ownText}", "set({toText}, {anyText})",
             "both({toItem}, {readItem})", "swap({toItem}, {toItem})", "{item}.grow()",
             'print("{}\\n", look({anyItem}))', "{ToItem} = {toItem}", "{ToText} = {toText}",
             "{ReadItem} = {readItem}", "{ReadText} = {readText}", "if {condition} { {steps} }",
             "if {condition} { {steps} } else { {steps} }", "if {condition} { {steps} {leave} }",
             "{MaybeItem} = {toMaybe}", "{MaybeItem} = None", "{Hook}.go = None",
             "{Hook} = {ownHook}", "clear(&{Hook})", "seen(&{Hook})", "{Hook}.go = {doer}",
             "if {MaybeItem} != None { {steps} }", "if {MaybeItem} == None { {leave} }",
             "if {Hook}.go != None { {step} if n < 99 { ({Hook}.go)() } {step} }",
             "{ let @MaybeItem = maybe({toItem}, {number}) if @MaybeItem != None { {step} "
             "show(@MaybeItem^.name) {step} @MaybeItem^.name = {ownText} } }",
             "{ let @MaybeItem = maybe({toItem}, {number}) if @MaybeItem != None { "
             "for i in 0..3 { show(@MaybeItem^.name) {step} @MaybeItem = None } } }",
             "{ let @Hook = {ownHook} if @Hook.go != None { {step} if n < 99 { (@Hook.go)() } "
             "{step} for i in 0..3 { if n < 99 { (@Hook.go)() } {step} } } }",
             "{ let @ToText = name_of({toMaybe}) if @ToText != None { {step} show(@ToText^) } }",
             "for i in 0..3 { {steps} }", "{ {steps} }",
             "for i in 0..3 { {steps} if i == 1 { {leave} } {steps} }",
             "for @Text in {texts} { {steps} }", "for @Item in {Items} { {steps} }",
             "for @Text in G { {steps} }",
             "for c in {anyText}.chars() { {step} if c == 't' { {leave} } }",
             "for @Item in {Box}.two { {steps} }",
             "for @Items in {Box}.rows { {steps} }",
             "{ let @Item = {ownItem} {ToItem} = &@Item {step} }",
             "{ let @Text = {ownText} {ReadText} = &@Text {step} }",
             "{ let @Text = {ownText} {ToText} = &@Text } {step}",
             "for @Item in {Items} { {step} {item} = @Item {leave} }",
             "for @Text in {texts} { {step} {text} = @Text {leave} }",
             "{ let @ReadText ^const str = {readText} _ = {ownItem} show(@ReadText^) {step} }",
             "{ let @ToText = {toText} _ = {ownItem} show(@ToText^) {step} }",
             "{ let @ToText = {toText} {step} show(@ToText^) }",
             "{ let @ReadText ^const str = &H _ = {ownItem} show(@ReadText^) }",
             "{ let @ReadText ^const str = &H {item} = {ownItem} show(@ReadText^) }",
             "{ let @ToText = {chosen} late(@ToText^) }", "late({anyText})",
             "{ let @Item = {ownItem} set(&@Item.name, { eat(@Item) {ownText} }) }",
             "ends({anyText}, {ownItem})", "ends(H, {ownItem})",
             "for @Text in G { _ = {ownItem} show(@Text) }",
             "for @Text in G { {step} show(@Text) }",
             "{ let @Item = {ownItem} let @ToText = choose({number}, {toItem}, &@Item, {anyItem}, "
             "{ownItem}) @Item = {ownItem} show(@ToText^) {steps} }",
             "{ let @Text str if {condition} { @Text = {ownText} } show(@Text) }",
             "{ let @Num usize if {condition} { @Num = {number} } _ = global(@Num) }",
             "poke()", "add({toStr}, {anyText})", "{Str}.push(\"{}\", {anyText})",
             "{Str}.clear()", "{Texts}.clear()", "{Items}.clear()",
             "if {Str}.len() > 0 { _ = {Str}.pop() }",
             "{Box} = {ownBox}", "{Box}.rows.push({ownItems})",
             "{Box}.two = [{ownItem}, {ownItem}]",
             "_ = {ownBox}", "_ = {ownSlot}", "{ToSlot}^ = {ownSlot}", "{ToSlot} = {toSlot}",
             "{ let @Text str {steps} @Text = {ownText} {steps} }",
             "{ let @Text str if {condition} { {steps} @Text = {ownText} } {steps} }",
             "{ let @Item Item if {condition} { @Item = {ownItem} } else { {steps} "
             "@Item = {ownItem} } {steps} }",
             "{ let @Num usize if {condition} { @Num = {number} } {steps} @Num = 1 {steps} }",
             "{ let @Num usize if {condition} { @Num = {number} } else { {leave} } {steps} }",
             "{ let @Arr str[2] @Arr[0] = {ownText} {steps} @Arr[1] = {ownText} {steps} }",
             "match {Slot} { Slot::full(@Item) -> { {steps} }, _ -> { {steps} } }",
             "match {ToSlot}^ { Slot::two { @Text, @Item } -> { {steps} }, _ -> { } }",
             "match {ownSlot} { Slot::full(@Item) -> { {steps} }, _ -> { {steps} } }",
             "match {ownSlot} { Slot::two { @Text, @Item } -> { {steps} }, _ -> { {steps} } }"],
}
FORMS["blockStep"] = [form for form in FORMS["step"] if "{steps}" in form]
FORMS["blockStep"] += 3 * [form for form in FORMS["step"]
                               if "choose(" in form or "eat(@Item)" in form]
NAMES = {
    "Item": "ownItem", "Text": "ownText", "Texts": "ownTexts", "Items": "ownItems",
    "Slot": "ownSlot", "Pair": "ownPair", "ToItem": "toItem", "ToText": "toText",
    "ReadItem": "readItem", "ReadText": "readText", "Box": "ownBox", "Str": "ownStr",
    "ToStr": "toStr", "ToSlot": "toSlot", "Num": "number",
    "Arr": "ownArr", "MaybeItem": "toMaybe", "Hook": "ownHook",
    "Do": "doer", "Eat": "eater", "Get": "getter",
}
WRITTEN = {
    "ToItem": "^Item", "ToText": "^str", "ReadItem": "^const Item", "ReadText": "^const str",
    "ToStr": "^String", "ToSlot": "^Slot", "Num": "usize", "Arr": "str[2]",
    "MaybeItem": "?^Item", "Do": "fn()", "Eat": "fn(own Item)",
    "Get": "fn(a ^Item, ^const Item) ^str from a",
}


class Maker:
    """Writes random statements. Most are wrong, and the checker decides which ones stay."""

    def __init__(self, r):
        self.r = r
        self.known = {kind: [] for kind in NAMES}
        self.count = 0
        self.left = 0

    def name(self, kind):
        self.count += 1
        return f"{kind[0].lower()}{kind[1:]}{self.count}"

    def make(self, kind, depth):
        if kind in NAMES:
            return self.r.choice(self.known[kind]) if self.known[kind] else None
        for _ in range(12):
            self.left -= 1
            if self.left < 0:
                return None
            forms = FORMS[kind]
            if depth <= 0 and "{" in forms[0]:
                forms = forms[:3]
            made = self.fill(self.r.choice(forms), depth - 1)
            if made:
                return made
        return None

    def fill(self, form, depth):
        inside = [(kind, self.name(kind)) for kind in dict.fromkeys(re.findall(r"@(\w+)", form))]
        pieces, chosen = [], {}
        for piece in re.split(r"(\{\w+\}|[@#]\w+)", form):
            if piece.startswith("#"):
                if piece not in chosen:
                    chosen[piece] = self.make(piece[1:], depth)
                piece = chosen[piece]
                if piece is None:
                    break
            elif piece.startswith("@"):
                kind, name = next(pair for pair in inside if pair[0] == piece[1:])
                if name not in self.known[kind]:
                    self.known[kind].append(name)
                piece = name
            elif re.fullmatch(r"\{\w+\}", piece):
                piece = self.make(piece[1:-1], depth)
                if piece is None:
                    break
            pieces.append(piece)
        for kind, name in inside:
            if name in self.known[kind]:
                self.known[kind].remove(name)
        return None if piece is None else "".join(pieces)

    def declaration(self, kind, depth):
        value = self.make(NAMES[kind], depth)
        if value is None:
            return None, None, None
        name = self.name(kind)
        return f"let {name} {WRITTEN.get(kind, '')} = {value}", kind, name


def run(command, folder, seconds=30, **variables):
    return subprocess.run(
        command, cwd=folder, capture_output=True, text=True, errors="replace",
        stdin=subprocess.DEVNULL, timeout=seconds, env={**os.environ, "DEBUGINFOD_URLS": "", **variables},
    )


class Endless(Exception):
    """The program does not end, or needs more and more memory."""


def run_program(command, folder, **variables):
    try:
        result = run(command, folder, 10, **variables)
    except subprocess.TimeoutExpired:
        raise Endless("the program does not end") from None
    if "rss limit exhausted" in result.stderr:
        raise Endless("the program needs too much memory")
    return result


def random_program(compiler, folder, r):
    start = re.sub(r"    fn drop.*\n", "", START)
    if r.random() < 0.7:
        start = START.replace(DROPS, r.choice([DROPS, CHANGES, CHANGES]))
    result = "&through^.name"
    head = start + CHOOSE + r.choice(["{\n", "from through {\n"])
    maker = Maker(r)
    maker.known["Item"] += ["lent", "kept"]
    maker.known["ToItem"] += ["through", "other"]
    lines = accepted_lines(compiler, folder, maker, head, f"\n{result}\n}}\nfn main() {{ }}\n", 6)
    for _ in range(25):
        maker.left = 400
        value = "part(other)" if r.random() < 0.3 else maker.make("toText", 4)
        if value and "choose(" not in value and is_accepted(
            compiler, folder, head + "\n".join([*lines, value]) + "\n}\nfn main() { }\n"
        ):
            result = value
            break
    head += "\n".join([*lines, result]) + "\n}\n" + WORK
    maker = Maker(r)
    maker.known["Item"] += ["lent", "kept"]
    maker.known["ToItem"].append("through")
    maker.known["ReadText"].append("word")
    lines = accepted_lines(compiler, folder, maker, head, END, LONGEST)
    maker.left = 400
    line = maker.fill(CHOSEN, 1)
    if line and is_accepted(compiler, folder, head + "\n".join([*lines, line]) + END):
        lines.append(line)
    return {"main.ay": head + "\n".join(lines) + END}


def is_accepted(compiler, folder, source):
    (folder / "main.ay").write_text(source)
    checked = run([compiler, "check", "main.ay"], folder)
    if checked.returncode not in (0, 1):
        raise RuntimeError(f"the checker stopped\n{checked.stderr[:500]}\n{source[-3000:]}")
    return checked.returncode == 0


def accepted_lines(compiler, folder, maker, head, end, longest):
    r, lines = maker.r, []
    for at in range(TRIES if longest == LONGEST else 4 * longest):
        kind = None
        maker.left = 400
        depth = r.choice([3, 5, 7])
        if at < len(NAMES) and longest == LONGEST:
            line, kind, name = maker.declaration(list(NAMES)[at % len(NAMES)], depth)
        elif r.random() < 0.15:
            line, kind, name = maker.declaration(r.choice(list(NAMES)), depth)
        else:
            line = maker.make("blockStep" if r.random() < 0.4 else "step", depth)
        is_dull = line and kind is None and len(line) < 40 and r.random() < 0.6
        if line is None or len(line) > 600 or is_dull:
            continue
        if longest < LONGEST and "choose(" in line:
            continue
        if is_accepted(compiler, folder, head + "\n".join([*lines, line]) + end):
            lines.append(line)
            if kind:
                maker.known[kind].append(name)
        if len(lines) == longest:
            break
    return lines


def every_program():
    text = (PROJECT / "tests/programs.txt").read_text()
    for at, case in enumerate(re.split(r"^===\n", text, flags=re.M)):
        parts = re.findall(r"^--- (\S+)\n(.*?)(?=^--- |\Z)", case, re.M | re.S)
        files = {name: body for name, body in parts if name != "answer"}
        if files:
            yield (at, dict(parts).get("answer", "")), files


def saved_programs():
    for (at, answer), files in every_program():
        if not answer.startswith("E "):
            yield f"saved program {at}", files


def test_files():
    for file in sorted((PROJECT / "tests").glob("*.ay")):
        text = file.read_text()
        names = re.findall(r"^!\[test\]\s*(?:pub )?fn (\w+)", text, re.M)
        if names and "fn main(" not in text:
            calls = "".join(f"    {name}()\n" for name in names)
            text = text.replace("![test]\n", "") + f"\nfn main() {{\n{calls}}}\n"
            yield file.name, {"main.ay": text}


def mistake_in(compiler, folder, runtime, is_compared):
    options, path = ["--release"], os.environ["PATH"]
    if not is_compared:
        options, path = [], f"{runtime.parent / 'no-clang'}:{path}"
    command = [compiler, "build", "main.ay", "-o", "fast", "--emit-llvm", *options]
    built = run(command, folder, PATH=path)
    if built.returncode:
        return f"does not build\n{built.stderr[:900]}"
    code = (folder / "fast.ll").read_text()
    slow = None
    for kind, (flags, options) in SANITIZERS.items():
        marked = re.sub(r"^(define .*\)[^{]*)\{$", rf"\1sanitize_{kind} {{", code, flags=re.M)
        (folder / "slow.ll").write_text(marked)
        clang = ["clang", "-O0", "-w", "-Wno-override-module", "-pthread", *flags]
        library = str(runtime.with_name(f"{kind}.o"))
        built = run([*clang, "slow.ll", library, "-o", "slow", "-lm"], folder)
        if built.returncode:
            return f"does not link\n{built.stderr[:500]}"
        slow = run_program(["./slow"], folder, **options)
        if "Sanitizer" in slow.stderr or "runtime error:" in slow.stderr:
            return slow.stderr[:1500]
    if is_compared:
        fast = run_program(["./fast"], folder)
        if (fast.returncode, fast.stdout) != (slow.returncode, slow.stdout):
            return "the optimized program prints something else"
    return ""


SANITIZERS = {
    "address": (
        ["-fsanitize=address,undefined"],
        {"ASAN_OPTIONS": "detect_leaks=1:exitcode=99:detect_stack_use_after_return=1"
         ":hard_rss_limit_mb=1000"},
    ),
    "memory": (
        ["-fsanitize=memory", "-fno-sanitize-memory-param-retval"],
        {"MSAN_OPTIONS": "exitcode=99:hard_rss_limit_mb=1000"},
    ),
}


def work(job):
    compiler, base, runtime, name, files, seed, is_compared = job
    folder = base / re.sub(r"\W", "-", name)
    folder.mkdir()
    try:
        if files is None:
            files = random_program(compiler, folder, random.Random(seed))
        for path, text in files.items():
            (folder / path).parent.mkdir(parents=True, exist_ok=True)
            (folder / path).write_text(text)
        return name, mistake_in(compiler, folder, runtime, is_compared), files
    except (Endless, RuntimeError, subprocess.TimeoutExpired) as error:
        return name, str(error), files or {}
    finally:
        shutil.rmtree(folder)


def build_runtimes(base):
    for kind, (flags, _) in SANITIZERS.items():
        command = ["clang", "-O1", "-w", "-g", *flags, "-c", "-o", str(base / f"{kind}.o")]
        subprocess.run([*command, str(PROJECT / "runtime/astry.c")], check=True)
    (base / "no-clang").mkdir()
    (base / "no-clang/clang").write_text("#!/bin/sh\n")
    (base / "no-clang/clang").chmod(0o755)


def main():
    compiler = str(Path(sys.argv[1]).resolve())
    seed = sys.argv[2] if len(sys.argv) > 2 else str(random.randrange(10**9))
    count = int(sys.argv[3]) if len(sys.argv) > 3 else 40
    print(f"seed {seed}, {count} random programs", flush=True)
    with tempfile.TemporaryDirectory() as folder:
        base = Path(folder)
        runtime = base / "runtime.o"
        build_runtimes(base)
        for text, wanted in (
            (FREED, "heap-use-after-free"), (LEFT, "LeakSanitizer"),
            (OUTSIDE, "heap-buffer-overflow"), (UNSET, "use-of-uninitialized-value"),
        ):
            planted = (compiler, base, runtime, "planted", {"main.ay": text}, "", True)
            found = work(planted)[1]
            if wanted not in found:
                print(f"failed: a mistake on purpose was not caught, {wanted}\nfound: {found}")
                sys.exit(1)

        jobs = [
            (compiler, base, runtime, name, files, "", False) for name, files in saved_programs()
        ]
        jobs += [(compiler, base, runtime, name, files, "", True) for name, files in test_files()]
        jobs += [
            (compiler, base, runtime, f"random program {at}", None, f"{seed}/{at}", True)
            for at in range(count)
        ]
        with ThreadPoolExecutor(os.cpu_count()) as pool:
            results = list(pool.map(work, jobs))
    wrong = [result for result in results if result[1]]
    for name, why, files in wrong[:5]:
        print(f"--- {name}\n{why}\n{files.get('main.ay', '')[-4000:]}")
    print(f"{len(results) - len(wrong)} right, {len(wrong)} wrong")
    sys.exit(bool(wrong))


if __name__ == "__main__":
    main()
