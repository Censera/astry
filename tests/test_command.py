"""Tests what `astry test` prints. usage: python3 -I tests/test_command.py <compiler>"""

import os
import pty
import re
import subprocess
import sys
import tempfile
from pathlib import Path

EXPECT = "pub fn expect(ok bool) require { ok } { }\n"

MISTAKES = [
    ("alloc i32<2> free p _ = p.<0>", 44, "this memory was already freed at main.ay:{line}:33"),
    ("alloc i32<2> free p free p", 40, "this memory was already freed at main.ay:{line}:33"),
    ("alloc i32<2> free p resize p<4>", 40, "this memory was already freed at main.ay:{line}:33"),
    (
        "alloc i32<2> let q = p resize p<4> let q.<0> = 1 free p", 59,
        "this memory was moved by the `resize` at main.ay:{line}:43",
    ),
    ("alloc i32<2> let p.<2> = 1 free p", 37, "this place is outside the memory from main.ay:{line}:20"),
    ("alloc i32<2> p.<1..3> = 1 free p", 33, "this place is outside the memory from main.ay:{line}:20"),
    ("alloc i32<2> free p _ = memset(p, 0, 8)", 44, "this memory was already freed at main.ay:{line}:33"),
    (
        "alloc i32<2> _ = memset(&p.<1>, 0, 4) _ = p.<0> free p", 62,
        "this place is empty, put a value in it with `let` first",
    ),
    ("alloc i32<2> _ = p.<1> free p", 37, "this place is empty, put a value in it with `let` first"),
    ("alloc i32<2> p.<1> = 1 free p", 33, "this place is empty, put a value in it with `let` first"),
    ("alloc str<2> _ = own p.<1> free p", 41, "this place is empty, put a value in it with `let` first"),
    (
        'alloc str<1> let p.<0> = "a" let p.<0> = "b" free p', 53,
        "this place still holds a value, take it out or replace it without `let`",
    ),
    (
        'alloc str<1> let p.<0> = "a" free p', 49,
        "a place in this memory still holds a value, take it out with `own` first",
    ),
    (
        'alloc str<1> let p.<0> = "a" resize p<0> free p', 49,
        "this cuts off a place that still holds a value, take it out with `own` first",
    ),
    (
        "alloc u8<19> p.<3..19> = 1 resize p<11> resize p<19> _ = p.<11> free p", 77,
        "this place is empty, put a value in it with `let` first",
    ),
    (
        'alloc str<1> let p.<0> = "a" resize p<3> free p', 61,
        "a place in this memory still holds a value, take it out with `own` first",
    ),
    (
        "alloc u8<1> free p for i in 0..1100 { let q = alloc u8<1> free q } free p", 87,
        "this memory was already freed at main.ay:{line}:32",
    ),
    (
        "alloc i32<1> let q = alloc i32<1> _ = p.distance(q) free q free p", 60,
        "these pointers belong to different memory, so there is no distance",
    ),
    (
        "alloc i32<2> p = &p.<1> resize p<3> free p", 44,
        "`resize` needs the pointer to the start of the memory from main.ay:{line}:20",
    ),
    ("alloc i32<2>", 20, "this memory was never freed"),
    (
        "alloc i32<2> p = &p.<1> free p", 44,
        "`free` needs the pointer to the start of the memory from main.ay:{line}:20",
    ),
    (
        "alloc i32<2> free p p = None _ = p.<0>", 53,
        "this pointer is `None`, so it points to nothing",
    ),
    ("alloc u8<1> let p^ = 1 _ = str::from_c(p) free p", 47, "this text has no zero byte at its end"),
    ("alloc u8<2> let p^ = 1 _ = str::from_c(p) free p", 47, "this text has no zero byte at its end"),
    (
        "alloc u8<1> free p _ = str::from_c(p)", 43,
        "this memory was already freed at main.ay:{line}:32",
    ),
    (
        "alloc u8<1> free p p = None _ = str::from_c(p)", 52,
        "this pointer is `None`, so it points to nothing",
    ),
    (
        "alloc u8<2> let p^ = 255 let p.<1> = 0 _ = str::from_c(p) free p", 63,
        "this text from C is not valid UTF-8",
    ),
    (
        "alloc i32<1> let p^ = 1 two(p as ^i32, p as ^const i32) free p", 44,
        "two pointers in this call share a place, and one of them can change it",
    ),
]


LONG_A, LONG_B = "a" * 60, "b" * 35
NOTHING = "fn main() { }\n"
CHOICES = """enum Way { None, Some(u8) }

fn number(text str) u8 {
    let n u8 = 0
    for i in 0..text.len() { n = n * 10 + (text.<i> - 48) }
    n
}

fn next(n u8) u8 { if n % 2 == 0 { n / 2 } else { n * 3 + 1 } }

fn added(n u8) u8 {
    let sum u8 = 200
    if n > 50 { sum += n }
    sum
}

fn moved(n u8) u8 {
    let place = n
    if n > 100 { place = place + 50 + 5 } else { place = place - 1 }
    place
}

fn fewer(n u8) i8 {
    let left i8 = -120
    if n >= 10 { left -= n as i8 }
    left
}

fn way(n u8) u8 {
    let found = if n == 0 { Way::None } else { Way::Some(n) }
    match found {
        Way::None -> 77,
        Way::Some(n) -> n
    }
}

fn main(args str<>) i32 {
    let n = number(args.<1>)
    match number(args.<0>) {
        1 -> println("{}", next(n)),
        2 -> println("{}", added(n)),
        3 -> println("{}", moved(n)),
        4 -> println("{}", fewer(n)),
        _ -> println("{}", way(n))
    }
    0
}
"""
LOOPS = """fn number(text str) usize {
    let n usize = 0
    for i in 0..text.len() { n = n * 10 + (text.<i> - 48) as usize }
    n
}

fn counted(items i32<>, start i32) i32 {
    let count = start
    for x in items { if x >= 0 { count += 1 } }
    count
}

fn small(items i32<>, start u8) u8 {
    let sum = start
    for x in items { sum += (x % 2) as u8 }
    sum
}

fn first(items i32<>, count usize) i32 {
    let sum = 0
    for i in 0..count { sum += items.<i> }
    sum
}

fn grid(items i32<>, width usize) i32 {
    let sum = 0
    for x in 0..width { sum += items.<1 * width + x> }
    sum
}

fn backwards(items ^i32<>, count usize) {
    for i in 0..count { items^.<items^.len() - 1 - i * 2> = i as i32 }
}

fn last(items i32<>, count usize) i32 {
    let found = -1
    for i in 0..=count {
        if i == 8 { break }
        found = items.<i>
    }
    found
}

fn apart(items i32<>, far usize) i32 {
    let sum = 0
    for i in 0..items.len() { if i + far < items.len() { sum += items.<i + far> } }
    sum
}

fn main(args str<>) i32 {
    let items i32<> = <>
    for i in 0..8 { items.push(i) }
    let n = number(args.<1>)
    match number(args.<0>) {
        1 -> println("{}", counted(items, n as i32)),
        2 -> println("{}", small(items, n as u8)),
        3 -> println("{}", first(items, n)),
        4 -> println("{}", grid(items, n - 3)),
        5 -> {
            backwards(&items, n)
            for x in items { println("{x}") }
        },
        6 -> println("{}", last(items, n)),
        _ -> println("{}", apart(items, n))
    }
    0
}
"""
RULES = """pub struct Player {
    pub health i32,
    pub place i32
}

apply Player {
    pub fn move(self ^Player, by i32) { self^.place += by }
}

pub fn is_strong(player Player) bool { player.health > 3 }

pub fn share(whole i32, parts i32) i32 { whole / parts }

pub fn item(items i32<>, at usize) i32 { items.<at> }

pub fn raise(sum ^i32, by i32) { sum^ += by }

pub fn harm(player Player, parts i32) i32 {
    if player.health < 2 { return -1 }
    if player.health > 5 { return player.place % 4 }
    player.place / parts % 9
}

pub fn cell(items i32<>, x usize, y usize) i32
require { x < 2 and y * 2 + x < items.len() }
{ items.<y * 2 + x> }

pub fn part(whole i32, parts i32) i32
require { parts != 0 }
{ whole / parts }

pub fn steps(n i32) i32 { if n < 2 { n } else { steps(n - 1) + steps(n - 2) } }

pub struct Point {
    pub x i32,
    pub y i32
}

apply Point {
    operator +(a Point, b Point) Point { Point { a.x + b.x, a.y + b.y } }
}

pub fn swapped(a Point) Point { Point { x = a.y, y = a.x } }

pub fn kept_in(a Point, most i32) Point {
    if a.x > most { return Point { most, a.y } }
    a
}

pub fn after(items i32<>, at usize) i32 {
    if at + 1 >= items.len() { return 50 }
    items.<at + 1>
}
"""
INSIDE = """use rules {
    Player, Point, after, cell, harm, is_strong, item, kept_in, part, raise, share, steps, swapped
}

fn number(text str) usize {
    let n usize = 0
    for i in 0..text.len() { n = n * 10 + (text.<i> - 48) as usize }
    n
}

fn strong(players Player<>, start i32) i32 {
    let count = start
    for i in 0..players.len() { if is_strong(players.<i>) { count += 1 } }
    count
}

fn total(items i32<>, count usize) i32 {
    let sum = 0
    for i in 0..count { sum += item(items, i) % 100 }
    sum
}

fn raised(items i32<>, start i32) i32 {
    let sum = start
    for i in 0..items.len() { raise(&sum, items.<i>) }
    sum
}

fn main(args str<>) i32 {
    let items i32<> = <>
    let players Player<> = <>
    for i in 0..8 {
        items.push(i)
        players.push(Player { health = i, place = i })
    }
    let n = number(args.<1>)
    match number(args.<0>) {
        1 -> println("{}", strong(players, n as i32)),
        2 -> println("{}", total(items, n)),
        3 -> println("{}", raised(items, n as i32)),
        4 -> {
            for i in 0..players.len() { players.<i>.move(n as i32) }
            for player in players { println("{}", player.place) }
        },
        5 -> {
            for i in 0..players.len() { players.<i + n>.move(1) }
            println("{}", players.<7>.place)
        },
        7 -> {
            let sum = n as i32
            for i in 0..players.len() { sum += harm(players.<i>, n as i32 % 7) }
            println("{sum}")
        },
        10 -> {
            let sum = 0
            for y in 0..n { sum += cell(items, 1, y) }
            println("{sum}")
        },
        11 -> {
            let sum = 0
            for i in 0..items.len() { sum += part(steps(items.<i>), n as i32 - 5) % 50 }
            println("{sum}")
        },
        9 -> {
            let points Point<> = <>
            for i in 0..8 { points.push(Point { i, 1 }) }
            for i in 0..points.len() { points.<i> += Point { n as i32, i as i32 } }
            for i in 0..points.len() { points.<i> = swapped(points.<7 - i>) }
            for i in 0..points.len() { points.<i> = kept_in(points.<i>, 4) + points.<0> }
            for point in points { println("{} {}", point.x, point.y) }
        },
        8 -> {
            let sum = 0
            for i in 0..n { sum += after(items, i) % 100 }
            println("{sum}")
        },
        _ -> {
            let sum = 0
            for i in 0..8 { sum += share(items.<i>, n as i32) % 10 }
            println("{sum}")
        }
    }
    0
}
"""
HANDS = """struct Two { first i32<>, second i32<> }

fn spread(from ^const i32<>, into ^i32<>) {
    for i in 0..into^.len() {
        for _ in 0..3 { into^.<i> = wrap { into^.<i> * 3 + from^.<i % from^.len()> } }
    }
}

fn traded(count usize) i32 {
    let a i32<> = <4, 5, 6, 7>
    let b i32<> = <1, 3, 5>
    let sum i32 = 0
    for i in 0..count {
        b.<i % 2> = 7
        let both = Two { a, b }
        b = both.first
        a = both.second
        sum = wrap { sum + a.<0> * 3 + b.<0> }
    }
    sum
}

fn fields(two ^Two) i32 {
    two^.first.<0> = 7
    two^.second.<0> = 9
    let held = two^.first.copy()
    two^.first = two^.second.copy()
    two^.second = held
    two^.first.<0> * 10 + two^.second.<0>
}

fn pointed(count usize) i32 {
    let a i32<> = <1, 2, 3>
    let b i32<> = <4, 5, 6>
    let sum i32 = 0
    for i in 0..count {
        a.<1> = 3
        let place = &a
        place^.<1> = i as i32
        b.<1> = a.<1>
        sum = wrap { sum * 5 + a.<1> + b.<1> }
    }
    sum
}

fn regrown(count usize) i32 {
    let a i32<> = <1>
    let b i32<> = <2>
    for i in 0..count {
        a.<0> = b.<b.len() - 1>
        b.push(a.<0> + i as i32)
        a.push(b.<0>)
    }
    a.<count> + b.<count>
}

fn main() {
    let from i32<> = <1, 2, 3>
    let into i32<> = <4, 5, 6, 7, 8>
    spread(&from, &into)
    for x in into { println("{x}") }
    println("{} {} {}", traded(1), traded(2), traded(9))
    let two = Two { <1, 2>, <3, 4> }
    println("{}", fields(&two))
    println("{} {}", pointed(6), regrown(9))
}
"""

SUMS = """fn total(a i32<>, from i32) i32 {
    let sum = from
    for x in a { sum += x }
    sum
}

fn both(a i32<>, b i32<>, from i32) i32 {
    let sum = from
    let most = 0
    for i in 0..a.len() {
        sum -= a.<i>
        let next = a.<i> + b.<i>
        if next > most { most = next }
    }
    sum + most
}

fn wide(a i32<>, b i32<>) i64 {
    let sum i64 = 0
    for i in 0..a.len() { sum += a.<i> as i64 * b.<i> as i64 }
    sum
}

fn several(a ^i32<>, b i32<>, by i32) {
    for i in 0..a^.len() {
        a^.<i> = a^.<i> + b.<i> - by
        a^.<i> = a^.<i> + 1
    }
}

fn steps(start u32, most i32) i32 {
    let n = start
    let count = 0
    while n != 1 and count < most {
        n = if n % 2 == 0 { n / 2 } else { n * 3 + 1 }
        count += 1
    }
    count
}

fn number(text str) u64 {
    let n u64 = 0
    for i in 0..text.len() { n = n * 10 + (text.<i> - 48) as u64 }
    n
}

fn main(args str<>) i32 {
    let a i32<> = <>
    let b i32<> = <>
    for i in 0..41 {
        a.push(i - 20)
        b.push(i * 3)
    }
    let n = number(args.<1>)
    let from = (n % 2147483648) as i32
    match args.<0> {
        "1" -> println("{}", total(a, from)),
        "2" -> println("{}", both(a, b, from)),
        "3" -> println("{}", wide(a, b)),
        "4" -> {
            b.<30> = from
            a.<9> = if from % 2 == 0 { -2147483648 } else { 5 }
            several(&a, b, 4)
            for x in a { println("{x}") }
        },
        _ -> println("{}", steps(n as u32, 1000))
    }
    0
}
"""

UNUSED = """struct Noisy { id i32 }

apply Noisy {
    fn drop(self ^Noisy) { println("dropped") }
}

fn second(_ i32, b i32, _ ^i32, _ own Noisy) i32 { b }

fn main() {
    let n = 5
    let taken = second(1, 2, &n, Noisy { 3 })
    let g fn(i32, str) i32 = (_, _) |-> 7
    let h fn(i32) i32 = _ |-> 9
    println("{} {} {}", taken, g(1, "x"), h(n))
}
"""

SLOW = """fn steps(start u64) i32 {
    let n = start
    let count = 0
    while n != 1 {
        n = if n % 2 == 0 { n / 2 } else { n * 3 + 1 }
        count += 1
    }
    count
}

fn total(a f32<>) f32 {
    let sum f32 = 0.0
    for x in a { sum += x }
    sum
}

fn scale(a ^i32<>, by i32) {
    for i in 0..a^.len() { a^.<i> = a^.<i> * by + a^.<i> * 2 }
}

fn clear_all(a ^i32<>) {
    let i usize = 0
    while i < a^.len() {
        a^.<i> = 0
        i += 1
    }
}

fn quiet(a ^i32<>, b i32<>, c f32<>) i32 {
    let sum = 0
    for i in 0..a^.len() { a^.<i> = a^.<i> + b.<i> }
    for x in b { sum += x }
    for i in 0..a^.len() { a^.<i> = wrap { a^.<i> * 3 } }
    let all f32 = 0.0
    for x in c { reorder { all += x } }
    for i in 0..9 { a^.<0> = b.<0> * i }
    sum + all as i32
}

fn main() {
    let a i32<> = <1, 2, 3>
    scale(&a, 2)
    _ = quiet(&a, <1, 2, 3>, <1.0>)
    clear_all(&a)
    println("{} {} {}", steps(27), total(<1.0, 2.0>), a.<0>)
}
"""

SLOW_ADVICE = """advice: this loop checks for overflow again after every 4 rounds

  main.ay:5:44
  5 |         n = if n % 2 == 0 { n / 2 } else { n * 3 + 1 }
    |                                            ^^^^^^^^^ the next round needs this result

  why
    Each round needs the result of the round before, so the program cannot
    check all rounds before the loop. It checks whether the numbers are
    small enough for the next 4 rounds, and repeats this until the loop
    ends.

  fix
    If the result can never be too big, put it in `wrap { }`:

    5 -         n = if n % 2 == 0 { n / 2 } else { n * 3 + 1 }
    5 +         n = if n % 2 == 0 { n / 2 } else { wrap { n * 3 + 1 } }

  cost
    A result that is too big no longer stops the program.

  turn off
    Write `round_overflow = false` under `[advice]` in `astry.toml`.


advice: this sum adds one number at a time

  main.ay:13:18
  13 |     for x in a { sum += x }
     |                  ^^^ another order would round differently

  why
    `f32` and `f64` round after every addition, so another order gives
    slightly different last digits. The compiler keeps your order. This
    stops the processor from adding several numbers at once.

  fix
    If the order does not matter, put it in `reorder { }`:

    13 -     for x in a { sum += x }
    13 +     for x in a { reorder { sum += x } }

  cost
    The last digits of the result can change.

  turn off
    Write `float_sum = false` under `[advice]` in `astry.toml`.


advice: this loop checks for overflow in every round

  main.ay:18:37
  18 |     for i in 0..a^.len() { a^.<i> = a^.<i> * by + a^.<i> * 2 }
     |                                     ^             - and here

  why
    After each of these calculations, the program checks that the result
    still fits into its type. This check stops the processor from
    calculating several numbers at once.

  fix
    If the result can never be too big, put it in `wrap { }`:

    18 -     for i in 0..a^.len() { a^.<i> = a^.<i> * by + a^.<i> * 2 }
    18 +     for i in 0..a^.len() { a^.<i> = wrap { a^.<i> * by + a^.<i> * 2 } }

  cost
    A result that is too big no longer stops the program.

  turn off
    Write `loop_overflow = false` under `[advice]` in `astry.toml`.


advice: this `while` checks its indexes in every round

  main.ay:23:11
  23 |     while i < a^.len() {
     |           ^

  why
    A `while` can change its variable in any way, so the program checks the
    index in every round. In a `for` with a range, the indexes are known
    before the loop, and the program checks them once.

  fix
    Write a `for`, and remove `let i` and `i += 1`:

    23 -     while i < a^.len() {
    23 +     for i in 0..a^.len() {

  turn off
    Write `while_index = false` under `[advice]` in `astry.toml`.


"""

PROCESSORS = [
    ("x86-64-dynamic", set()),
    ("x86-64", set()),
    ("x86-64-v2", {"sse4_2", "popcnt", "ssse3", "cx16"}),
    ("x86-64-v3", {"avx2", "bmi1", "bmi2", "fma", "f16c", "movbe", "abm"}),
    ("x86-64-v4", {"avx2", "bmi2", "avx512f", "avx512bw", "avx512cd", "avx512dq", "avx512vl"}),
]

ROWS = """fn add(a ^i32<>, b i32<>) { for i in 0..a^.len() { a^.<i> = a^.<i> + b.<i> } }

fn lower(a ^u8<>, by u8) { for i in 0..a^.len() { if a^.<i> > 9 { a^.<i> -= by } } }

fn grow(a ^i16<>, by i16) { for i in 0..a^.len() { a^.<i> = a^.<i> * by } }

fn run_on(a ^i32<>, b i32<>) { for i in 1..a^.len() { a^.<i> = a^.<i - 1> + b.<i> } }

fn turn(a ^i32<>, b i32<>) { for i in 0..a^.len() { a^.<i> = -b.<i> } }

fn two(a ^i32<>, b i32<>) {
    for i in 0..a^.len() {
        a^.<i> = a^.<i> + b.<i>
        a^.<i> = 7 / (a^.<i> + 2147483647)
    }
}

fn most(a i32<>, b i32<>) i32 {
    let best = 0
    for i in 0..a.len() {
        let sum = a.<i> + b.<i>
        if sum > best { best = sum }
    }
    best
}

fn number(text str) usize {
    let n usize = 0
    for i in 0..text.len() { n = n * 10 + (text.<i> - 48) as usize }
    n
}

fn main(args str<>) i32 {
    let a i32<> = <>
    let b i32<> = <>
    let bytes u8<> = <>
    let small i16<> = <>
    for i in 0..37 {
        a.push(i)
        b.push(i * 3)
        bytes.push(i as u8)
        small.push(i as i16)
    }
    let at = number(args.<1>)
    if at < 37 {
        a.<at> = 2147483647
        b.<at> = if args.<0> == "5" { -2147483648 } else { 1 }
        bytes.<at> = 10
        small.<at> = 30000
    }
    match args.<0> {
        "1" -> add(&a, b),
        "2" -> lower(&bytes, 10 + (at % 2) as u8),
        "3" -> grow(&small, 3),
        "4" -> run_on(&a, b),
        "5" -> turn(&a, b),
        "6" -> two(&a, b),
        _ -> println("{}", most(a, b))
    }
    for i in 0..37 { println("{} {} {}", a.<i>, bytes.<i>, small.<i>) }
    0
}
"""

ITSELF = """fn number(text str) i32 {
    let n = 0
    for i in 0..text.len() { if text.<i> != 45 { n = n * 10 + (text.<i> - 48) as i32 } }
    if text.len() > 0 and text.<0> == 45 { 0 - n } else { n }
}

fn fibonacci(n i32) i32 { if n < 2 { n } else { fibonacci(n - 1) + fibonacci(n - 2) } }

fn early(n i32) i32 {
    if n == 0 or n == 1 { return n }
    let first = early(n - 1)
    first + early(n - 2)
}

fn total(n i32) i32 { if n <= 0 { 0 } else { total(n - 1) + n } }

fn choose(n i32, k i32) i32 {
    if k == 0 or n == k { 1 } else if n < 1 { 0 } else { choose(n - 1, k - 1) + choose(n - 1, k) }
}

fn small(n u8) u8 { if n < 2 { n } else { small(n - 1) + small(n - 2) } }

fn below(n i32) i32 { if n < 2 { n - 5 } else { below(n - 1) + below(n - 2) } }

fn large(n i32) i32 { if n < 2 { 300000000 } else { large(n - 1) + large(n - 2) } }

fn mixed(n i32) i32 { if n < 2 { 2147483647 } else { (1 - n) + mixed(n - 1) } }

fn main(args str<>) i32 {
    let n = number(args.<1>)
    match number(args.<0>) {
        1 -> println("{}", fibonacci(n)),
        2 -> println("{}", early(n)),
        3 -> println("{}", total(n)),
        4 -> println("{}", choose(n, 3)),
        5 -> println("{}", small(n as u8)),
        6 -> println("{}", below(n)),
        7 -> println("{}", large(n)),
        _ -> println("{}", mixed(n))
    }
    0
}
"""

CHOSEN = """fn number(text str) usize {
    let n usize = 0
    for i in 0..text.len() { n = n * 10 + (text.<i> - 48) as usize }
    n
}

fn change(items ^i32<>, step fn(i32) i32) {
    for i in 0..items^.len() { items^.<i> = step(items^.<i>) }
}

fn visit(items i32<>, each_one fn(i32)) {
    for x in items {
        if x == 6 { break }
        each_one(x)
    }
}

fn merge(items i32<>, join fn(i32, i32) i32) i32 {
    let sum = 0
    for x in items { sum = join(sum, x) }
    sum
}

fn adder(n i32) fn(i32) i32 { x |-> x + n }

fn chosen(list own i32<>) fn(i32) i32 { x |-> list.<x as usize % 3> + list.len() as i32 }

fn small(x i32) i32
require { x < 7 }
{ x * 2 }

fn show(items i32<>) { for x in items { println("{x}") } }

fn main(args str<>) i32 {
    let items i32<> = <>
    for i in 0..8 { items.push(i) }
    let n = number(args.<1>) as i32
    match number(args.<0>) {
        1 -> change(&items, x |-> x + n),
        2 -> {
            let sum = n
            visit(items, x |-> { sum += x * 10 })
            println("{sum}")
        },
        3 -> {
            let run = chosen(<n, 5, 9>)
            let same = run.copy()
            change(&items, run)
            change(&items, same)
            println("{}", run(n))
        },
        4 -> {
            let steps fn<>(i32) i32 = <adder(n), small, adder(1)>
            for i in 0..4 { change(&items, steps.<i % 3>) }
        },
        5 -> println("{}", merge(items, (sum, x) |-> if sum > n { sum - n } else { sum + x })),
        6 -> {
            change(&items, x |-> x XOR n)
            change(&items, x |-> x SHR 1)
            change(&items, x |-> if x < n { x + 1 } else { 0 })
            change(&items, x |-> x * 2)
        },
        7 -> {
            let most = n
            for i in 0..items.len() {
                let x = items.<i>
                if x > most { continue }
                items.<i> = most - x + n
            }
        },
        _ -> change(&items, x |-> {
            if x % 2 == 0 { return x }
            x / n
        })
    }
    show(items)
    0
}
"""
READABLE = [
    (
        "three branches",
        "fn f(n i32) i32 {\n    if n > 2 { return 1 } else if n > 1 { 2 } else { 3 }\n}\n\nfn main() { _ = f(1) }\n",
        "fn f(n i32) i32 {\n    if n > 2 {\n        return 1\n    } else if n > 1 {\n        2\n    } else {\n"
        "        3\n    }\n}\n\nfn main() { _ = f(1) }\n",
    ),
    (
        "three short values",
        *["fn f(n i32) i32 {\n    if n > 2 { 1 } else if n > 1 { -n } else { n + 3 }\n}\n\nfn main() { _ = f(1) }\n"] * 2,
    ),
    (
        "three long values",
        'fn f(n i32) str {\n    if n > 2 { "a" } else if n > 1 { "b" } else { "abcdefghijklmnopqrstu" }\n}\n\n'
        "fn main() { _ = f(1) }\n",
        'fn f(n i32) str {\n    if n > 2 {\n        "a"\n    } else if n > 1 {\n        "b"\n    } else {\n'
        '        "abcdefghijklmnopqrstu"\n    }\n}\n\nfn main() { _ = f(1) }\n',
    ),
    (
        "three arms",
        "fn f(n i32) i32 {\n    match n { 1 -> 2, 2 -> 3, _ -> 4 }\n}\n\nfn main() { _ = f(1) }\n",
        "fn f(n i32) i32 {\n    match n {\n        1 -> 2,\n        2 -> 3,\n        _ -> 4\n    }\n}\n\n"
        "fn main() { _ = f(1) }\n",
    ),
    (
        "block in a block",
        "fn main() { for i in 0..3 { if i > 1 { print(\"{i}\") } } }\n",
        "fn main() {\n    for i in 0..3 {\n        if i > 1 { print(\"{i}\") }\n    }\n}\n",
    ),
    (
        "and with or",
        "fn f(a bool, b bool, c bool) bool {\n    let d = a\n    // d\n    a and b or not c and d or c\n}\n\n"
        "fn main() { _ = f(true, false, true) }\n",
        "fn f(a bool, b bool, c bool) bool {\n    let d = a\n    // d\n    (a and b) or (not c and d) or c\n}\n\n"
        "fn main() { _ = f(true, false, true) }\n",
    ),
    (
        "room for arms",
        f'fn f(n i32) str {{\n    match n {{\n        1 -> "a",\n        _ ->\n            "{LONG_A}" .. "{LONG_B}"\n'
        "    }\n}\n\nfn main() { _ = f(1) }\n",
        f'fn f(n i32) str {{\n    match n {{\n        1 -> "a",\n        _ -> "{LONG_A}" .. "{LONG_B}"\n'
        "    }\n}\n\nfn main() { _ = f(1) }\n",
    ),
    (
        "room for constants",
        f'const A = "a"\nconst B = "{LONG_A}" .. "{LONG_B}"\n\nconst C = "{LONG_A}" .. "{LONG_B}"\n\n{NOTHING}',
        f'const A = "a"\nconst B = "{LONG_A}" .. "{LONG_B}"\n\nconst C = "{LONG_A}" ..\n    "{LONG_B}"\n\n{NOTHING}',
    ),
    (
        "room for a table",
        *[f'struct P {{ a str, b str }}\n\nfn main() {{\n    let v = <\n        P {{ "{LONG_A}", "{LONG_B}" }},\n'
        '        P { "a", "b" }\n    >\n    _ = v\n}\n'] * 2,
    ),
]

ONLY_READ = """fn reads(p ^i32<>) i32 { p^.<0> }
fn grows(p ^i32<>) { p^.push(1) }
fn lends(p ^i32<>) { grows(p) }
fn gives(p ^i32<>) ^i32 { &p^.<0> }
fn keeps(p ^i32<>) { let q = p q^.push(2) }
fn unused(p ^i32<>) { }
fn main() { let v = <1> grows(&v) lends(&v) gives(&v)^ = 3 keeps(&v) unused(&v) _ = reads(&v) }
"""


def run(compiler, folder, *words):
    command = [compiler, *words]
    result = subprocess.run(command, cwd=folder, capture_output=True, text=True, timeout=60)
    return result.returncode, without_time(result.stdout), without_time(result.stderr)


def processor_flags():
    for line in Path("/proc/cpuinfo").read_text().splitlines():
        if line.startswith("flags"):
            return set(line.split(":")[1].split())
    return set()


def without_time(text):
    return re.sub(r" in (\d+ ms|\d+\.\d s)\n", " in TIME\n", text)


def shown_in_terminal(compiler, folder, *words, **variables):
    terminal, end = pty.openpty()
    environment = {**os.environ, "TERM": "xterm", **variables}
    if "NO_COLOR" not in variables:
        environment.pop("NO_COLOR", None)
    process = subprocess.Popen(
        [compiler, *words], cwd=folder, stdin=end, stdout=end, stderr=end, env=environment
    )
    os.close(end)
    shown = b""
    while True:
        try:
            piece = os.read(terminal, 4096)
        except OSError:
            break
        if not piece:
            break
        shown += piece
    os.close(terminal)
    process.wait(timeout=60)
    return without_time(shown.decode().replace("\r\n", "\n"))


def shown_without_timer(*given, **variables):
    shown = shown_in_terminal(*given, **variables)
    return re.sub(r"\r\x1b\[K\x1b\[\?7l[^\r\n]* \d+ s\x1b\[\?7h", "", shown)


def memory_results(compiler):
    source = "ext fn memset(p raw ^i32, n i32, count usize) raw ^i32 "
    source += "fn two(a ^i32, b ^const i32) { a^ = b^ } "
    printed = ""
    reported = ""
    for number, (words, column, message) in enumerate(MISTAKES, 1):
        source += f"![test] fn t{number}() {{\n  unsafe {{ let p = {words} }} }}\n"
        printed += f"failed  t{number} in TIME\n"
        line = number * 2
        reported += f"error: {message.format(line=line)}\n  main.ay:{line}:{column}\n"
    printed += f"0 passed, {len(MISTAKES)} failed in TIME\n"
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "main.ay").write_text(source)
        found = run(compiler, folder, "test", "main.ay")
    return [("mistakes with memory", (1, printed, reported), found)] + strayed_pointers(compiler)


def strayed_pointers(compiler):
    leaves = (101, "", "error: this pointer would leave the memory from main.ay:4:9\n  main.ay:5:10\n")
    place = (101, "", "error: this place is outside the memory from main.ay:4:9\n  main.ay:5:10\n")
    empty = (101, "", "error: this pointer is `None`, so it points to nothing\n  main.ay:5:10\n")
    fine = (0, "fine\n", "")
    found = []
    for move, wanted in (
        ("&p.<2>", fine), ("&p.<0>", fine), ("&none.<0>", fine), ("&p.<3>", leaves),
        ("&p.<-1>", leaves), ("&p.<1000000000>", leaves), ("&p.<-1000000000>", leaves),
        ("&p.<i64::min>", leaves), ("&p.<i64::max>", leaves),
        ("&p.<2>.b", place), ("&p.<1>.b", fine), ("&none.<1>", empty), ("&none.<0>.b", empty),
    ):
        source = (
            "struct Two { a i64, b i64 }\nfn main() { unsafe {\nlet none raw ^Two = None let p =\n"
            f"        alloc Two<2>\n_ =     {move}\n"
            'free p println("fine") } }\n'
        )
        with tempfile.TemporaryDirectory() as folder:
            Path(folder, "main.ay").write_text(source)
            found.append((f"strayed: {move}", wanted, run(compiler, folder, "run", "main.ay")))
    return found


def results_of(compiler):
    source = (
        "use other\n![test] fn first() { other::expect(1 + 1 == 2) }\n"
        "![test,] fn second() { print(\"hello\\n\") other::expect(1 > 2) }\n"
        "![test]\nfn third() { let v = <1> _ = v.pop() _ = v.pop() }\n"
        "![test]\nfn fourth() { let s = String::new() _ = s.pop() }\n"
        "![test]\nfn fifth() { _ = \"a\\0b\".to_c() }\n"
    )
    other = "mod other\n" + EXPECT + "![test] pub fn inner() require { true } { }\n"
    printed = (
        "ok      first in TIME\nhello\nfailed  second in TIME\nfailed  third in TIME\n"
        "failed  fourth in TIME\nfailed  fifth in TIME\nok      inner in TIME\n2 passed, 4 failed in TIME\n"
    )
    reported = (
        "error: this call breaks the `require` at other.ay:2:24\n  main.ay:3:41\n"
        "error: this dynamic array is empty\n  main.ay:5:42\n"
        "error: this text is empty\n  main.ay:7:41\n"
        "error: this text has a zero byte inside, where C would end it\n  main.ay:9:18\n"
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
            "error: a program needs `fn main` in its main file\n\n  main.ay:1:1\n"
            "  1 | use other\n    | ^^^\n\n\n1 error\n"
        )
        no_main = (1, "", shown)
        found.append(("no main", no_main, run(compiler, folder, "check", "main.ay")))
        main.write_text(source + "fn main() { print(\"run\") }\n")
        found.append(("run", (0, "run", ""), run(compiler, folder, "run", "main.ay")))
        _, _, _ = run(compiler, folder, "build", "main.ay", "--emit-llvm")
        text = Path(folder, "main.ll").read_text()
        found.append(("left out", False, "main::first" in text or "other::inner" in text))
        main.write_text("ext fn no_such(x i32) i32\nfn main() { _ = no_such(1) }")
        missing = (
            "error: there is no C function `no_such`\n\n  main.ay:1:8\n"
            "  1 | ext fn no_such(x i32) i32\n    |        ^^^^^^^\n"
            "\n  fix\n    Check the name, or add the library that has it to `[libraries]` in\n    `astry.toml`.\n\n\n"
            "1 error, nothing was built\n"
        )
        found.append(("no C function", (1, "", missing), run(compiler, folder, "run", "main.ay")))
        main.write_text(ONLY_READ)
        advice = (
            "advice: `p` is only read, so `^const` is enough\n"
            "\n"
            "  main.ay:1:10\n"
            "  1 | fn reads(p ^i32<>) i32 { p^.<0> }\n"
            "    |          ^\n"
            "\n"
            "  why\n"
            "    With `^`, the function may change the value, so nothing else can use it\n"
            "    during the call. This function only reads it. With `^const`, others can\n"
            "    read the value at the same time.\n"
            "\n"
            "  fix\n"
            "    Write `^const` in the type:\n"
            "\n"
            "    1 - fn reads(p ^i32<>) i32 { p^.<0> }\n"
            "    1 + fn reads(p ^const i32<>) i32 { p^.<0> }\n"
            "\n"
            "  turn off\n"
            "    Write `only_read = false` under `[advice]` in `astry.toml`.\n"
            "\n"
            "\n"
        )
        code, printed, shown = run(compiler, folder, "check", "main.ay")
        found.append(("advice", (0, "", advice), (code, printed, shown.split("Checked")[0])))
        main.write_text("fn f(a fn<>(i32) i32<>, b fn[1](i32) i32) { }\nfn main() { f(<>, [x |-> x]) }")
        hard = (
            "advice: an array of functions that return arrays is easier to read with a name\n"
            "\n"
            "  main.ay:1:8\n"
            "  1 | fn f(a fn<>(i32) i32<>, b fn[1](i32) i32) { }\n"
            "    |        ^^\n"
            "\n"
            "  why\n"
            "    In `fn<>(i32) i32<>`, the first `<>` belongs to the functions, and the\n"
            "    last one to their result. The two are easy to confuse.\n"
            "\n"
            "  fix\n"
            "    Write `type Name = fn(..) ..`, and then `Name<>`.\n"
            "\n"
            "  turn off\n"
            "    Write `function_arrays = false` under `[advice]` in `astry.toml`.\n"
            "\n"
            "\n"
        )
        code, printed, shown = run(compiler, folder, "check", "main.ay")
        found.append(("array advice", (0, "", hard), (code, printed, shown.split("Checked")[0])))
        main.write_text("fn main() { let n = 1 reorder { n += 1 } }")
        idle = (
            "advice: `reorder` does nothing here, the block has no `f32` or `f64` math\n"
            "\n"
            "  main.ay:1:23\n"
            "  1 | fn main() { let n = 1 reorder { n += 1 } }\n"
            "    |                       ^^^^^^^\n"
            "\n"
            "  why\n"
            "    `reorder` lets the compiler change the order of `f32` and `f64` math.\n"
            "    This block has none, so `reorder` changes nothing. It covers only math\n"
            "    written inside the block, not the functions that the block calls.\n"
            "\n"
            "  fix\n"
            "    Remove `reorder`, or put it directly around the math.\n"
            "\n"
            "  turn off\n"
            "    Write `idle_reorder = false` under `[advice]` in `astry.toml`.\n"
            "\n"
            "\n"
        )
        code, printed, shown = run(compiler, folder, "check", "main.ay")
        found.append(("idle advice", (0, "", idle), (code, printed, shown.split("Checked")[0])))
        main.write_text(UNUSED)
        for mode in ([], ["--release"]):
            found.append((f"unused parameters {mode}", (0, "dropped\n2 7 9\n", ""), run(compiler, folder, "run", "main.ay", *mode)))
        found.append(("no advice for unused parameters", False, "advice" in run(compiler, folder, "check", "main.ay")[2]))
        main.write_text(SLOW)
        code, printed, shown = run(compiler, folder, "check", "main.ay")
        found.append(("speed advice", (0, "", SLOW_ADVICE), (code, printed, shown.split("Checked")[0])))
        main.write_text("fn main() { let x = 0.5 _ = x as f32 _ = 0.5 as f32 _ = 1 as f32 }")
        exact = (
            "advice: this `as` stops the program when `f32` cannot hold the value exactly\n"
            "\n"
            "  main.ay:1:29\n"
            "  1 | fn main() { let x = 0.5 _ = x as f32 _ = 0.5 as f32 _ = 1 as f32 }\n"
            "    |                             ^\n"
            "\n"
            "  why\n"
            "    An `f32` keeps about 7 digits, and an `f64` about 16. `as` never changes\n"
            "    a value silently, so it stops the program when digits would be lost.\n"
            "    This happens even with 0.1.\n"
            "\n"
            "  fix\n"
            "    To round to the nearest `f32`, write `.to_f32()`.\n"
            "\n"
            "  turn off\n"
            "    Write `exact_f32 = false` under `[advice]` in `astry.toml`.\n"
            "\n"
            "\n"
        )
        code, printed, shown = run(compiler, folder, "check", "main.ay")
        found.append(("exact advice", (0, "", exact), (code, printed, shown.split("Checked")[0])))
        code, _, shown = run(compiler, folder, "build", "main.ay")
        found.append(("no advice", (0, False), (code, "advice" in shown)))
        main.write_text("fn main() { }")
        none = (0, "There are no tests.\n", "")
        found.append(("no tests", none, run(compiler, folder, "test", "main.ay")))
        refusal = "error: `test` does not keep files, use `build` for `-o` and `--emit-llvm`\n"
        found.append(("-o", (1, "", refusal), run(compiler, folder, "test", "main.ay", "-o", "x")))
    return found


def feedback_results(compiler):
    found = []

    def check(name, wanted, *words, use=run, **variables):
        found.append((name, wanted, use(compiler, folder, *words, **variables)))

    def live(*texts):
        return "".join(f"\r\x1b[K\x1b[?7l{text}\x1b[?7h" for text in texts) + "\r\x1b[K"

    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "a.ay").write_text('fn main() { print("hi\\n") }')
        Path(folder, "bad.ay").write_text("fn main() { a b }")
        Path(folder, "c.ay").write_text(
            "use d\next fn abort()\n![test] fn same() { }\n![test] fn crash() { abort() }\n"
        )
        Path(folder, "d.ay").write_text('![test] fn same() { eprint("note\\n") }\n')
        check("build", (0, "", "Built a in TIME\n"), "build", "a.ay")
        check(
            "build --release", (0, "", "Built x (release) in TIME\n"),
            "build", "a.ay", "--release", "-o", "x",
        )
        check("check", (0, "", "Checked 1 file in TIME\n"), "check", "a.ay")
        code, _, shown = run(compiler, folder, "build", "bad.ay")
        found.append(("bad build", (1, True), (code, shown.endswith("2 errors, nothing was built\n"))))
        code, _, shown = run(compiler, folder, "check", "bad.ay")
        found.append(("bad check", (1, True), (code, shown.endswith("\n2 errors\n"))))
        printed = (
            "ok      c::same in TIME\nfailed  crash in TIME\nok      d::same in TIME\n"
            "2 passed, 1 failed in TIME\n"
        )
        shown = "note\nerror: `crash` ended with code 134\n"
        check("crash", (1, printed, shown), "test", "c.ay")
        steps = live("\x1b[1;32mChecking\x1b[0m a.ay", "\x1b[1;32mCompiling\x1b[0m a.ay")
        green = "\x1b[1;32mBuilt\x1b[0m"
        check(
            "terminal", steps + f"\r\x1b[K{green} a in TIME\n", "build", "a.ay",
            use=shown_without_timer,
        )
        check("terminal run", steps + "hi\n", "run", "a.ay", use=shown_without_timer)
        Path(folder, "slow.ay").write_text(
            "use std/time\n![test] fn slow() { _ = time::sleep(time::millis(1200)) }\n"
            '![test] fn quick() { println("said") }\n![test] fn wrong() { let v i32<> = <> _ = v.pop() }\n'
        )
        testing = "\x1b[1;32mTesting\x1b[0m"
        ok = "\x1b[1;32mok\x1b[0m      "
        steps = live("\x1b[1;32mChecking\x1b[0m slow.ay", "\x1b[1;32mCompiling\x1b[0m slow.ay")
        steps += live(f"{testing} 1 of 3 slow") + f"{ok}slow in TIME\n"
        steps += live(f"{testing} 2 of 3 quick") + f"said\n{ok}quick in TIME\n"
        steps += live(f"{testing} 3 of 3 wrong") + "\x1b[1;31mfailed\x1b[0m  wrong in TIME\n\r\x1b[K"
        steps += "error: this dynamic array is empty\n  slow.ay:4:43\n"
        steps += "\x1b[1;32m2 passed\x1b[0m, \x1b[1;31m1 failed\x1b[0m in TIME\n"
        check("terminal test", steps, "test", "slow.ay", use=shown_without_timer)
        shown = shown_in_terminal(compiler, folder, "test", "slow.ay")
        found.append(("timer", True, live(f"{testing} 1 of 3 slow 1 s")[:-4] in shown))
        code, printed, shown = run(compiler, folder, "test", "slow.ay", "--jobs", "3")
        lines = printed.splitlines()
        together = (1, "ok      slow in TIME", "error: this dynamic array is empty\n  slow.ay:4:43\n")
        found.append(("jobs", together, (code, lines[-2], shown)))
        for words, message in (
            (("test", "a.ay", "--jobs"), "`--jobs` needs a number from 1 to 256 after it"),
            (("test", "a.ay", "--jobs", "0"), "`--jobs` needs a number from 1 to 256 after it"),
            (("test", "a.ay", "--jobs", "257"), "`--jobs` needs a number from 1 to 256 after it"),
            (("run", "a.ay", "--jobs", "2"), "`--jobs` is only for `test`"),
        ):
            check(" ".join(words), (1, "", f"error: {message}\n"), *words)
        check("dumb", "Built a in TIME\n", "build", "a.ay", use=shown_without_timer, TERM="dumb")
    return found


def project_results(compiler):
    found = []

    def check(name, wanted, folder, *words):
        found.append((name, wanted, run(compiler, folder, *words)))

    with tempfile.TemporaryDirectory() as start:
        top = Path(start)
        nothing = (
            "error: there is no `astry.toml` in this folder or above it\n"
            "write the file, as in `astry run main.ay`, or make a project with `astry init`\n"
        )
        check("version", (0, "astry 0.1.5\n", ""), top, "--version")
        code, shown, errors = run(compiler, top)
        found.append(("help", (0, True, ""), (code, "\nCommands:\n" in shown, errors)))
        found.append(("help has no color", False, "\x1b" in shown))
        for words in (["--help"], ["build", "-h"]):
            check(f"help {words}", (0, shown, ""), top, *words)
        colored = shown_in_terminal(compiler, top, "--help")
        found.append(("colored help", True, "\x1b[1;36mbuild\x1b[0m" in str(colored)))
        plain = shown_in_terminal(compiler, top, "--help", NO_COLOR="1")
        found.append(("NO_COLOR disables color", False, "\x1b" in plain))
        empty = shown_in_terminal(compiler, top, "--help", NO_COLOR="")
        found.append(("empty NO_COLOR keeps color", colored, empty))
        see = "\nsee `astry --help`\n"
        check("unknown", (1, "", "error: `biuld` is not a command" + see), top, "biuld")
        no_name = "error: `new` needs one name, as in `astry new hello`" + see
        check("new without name", (1, "", no_name), top, "new")
        check("option", (1, "", "error: `--fast` is not an option" + see), top, "run", "--fast")
        check("no project", (1, "", nothing), top, "check")
        created = "Created hello, start it with `cd hello` and `astry run`\n"
        check("new", (0, "", created), top, "new", "hello")
        check("new again", (1, "", "error: `hello` already exists\n"), top, "new", "hello")
        hello = top / "hello"
        files = sorted(str(path.relative_to(hello)) for path in hello.rglob("*") if path.is_file())
        found.append(("new files", [".gitignore", "astry.toml", "src/main.ay"], files))
        found.append(("new settings", 'name = "hello"\n', (hello / "astry.toml").read_text()))
        check("run", (0, "Hello, world!\n", ""), hello, "run")
        check("check below", (0, "", "Checked 1 file in TIME\n"), hello / "src", "check")
        built = "Built target/debug/hello in TIME\n"
        check("build", (0, "", built), hello, "build")
        built = "Built ../target/release/hello (release) in TIME\n"
        check("build below", (0, "", built), hello / "src", "build", "--release")
        for kind in ("debug", "release"):
            shown = run(hello / "target" / kind / "hello", hello)
            found.append((f"built {kind}", (0, "Hello, world!\n", ""), shown))
        existing = "error: this folder already has an `astry.toml`\n"
        check("init again", (1, "", existing), hello, "init")

        (hello / "src/app.ay").write_text(
            'fn main(args str<>) i32 { for a in args { print("{a}\\n") } 0 }\n'
        )
        (hello / "astry.toml").write_text('name = "hello"\nmain = "src/app.ay"\n')
        check("other main", (0, "one\ntwo\n", ""), hello, "run", "--", "one", "two")
        check("written file", (0, "Hello, world!\n", ""), hello, "run", "src/main.ay")
        (hello / "astry.toml").write_text('name = "hello"\nmain = "src/no.ay"\n')
        missing = (
            "error: there is no file `src/no.ay`\n\n  astry.toml:2:8\n"
            '  2 | main = "src/no.ay"\n    |        ^^^^^^^^^^^\n\n\n1 error\n'
        )
        check("missing main", (1, "", missing), hello, "run")

        (hello / "src/main.ay").write_text(
            'fn main() { let a u8 = 250 for _ in 0..10 { a += 1 } print("{a}\\n") }\n'
        )
        stopped = "error: this result does not fit in `u8`\n  src/main.ay:1:45\n"
        settings = hello / "astry.toml"
        settings.write_text('name = "hello"\n\n[debug]\noptimize = "speed"\n')
        check("fast debug", (101, "", stopped), hello, "run")
        check("usual release", (101, "", stopped), hello, "run", "--release")
        settings.write_text('name = "hello"\n\n[release]\nchecks = true\noptimize = "size"\n')
        check("checked release", (101, "", stopped), hello, "run", "--release")
        check("file without settings", (101, "", stopped), hello, "run", "src/main.ay", "--release")
        settings.write_text('name = "hello"\n\n[debug]\nchecks = false\n')
        unchecked = (
            "error: a debug program always has its checks\n\n  astry.toml:4:10\n"
            "  4 | checks = false\n    |          ^^^^^\n"
            "\n  fix\n    For a fast program without them, build with `--release`.\n\n\n1 error\n"
        )
        check("debug without checks", (1, "", unchecked), hello, "run")

        (hello / "src/main.ay").write_text('fn main() { println("new") }\n')
        for level, needed in PROCESSORS:
            settings.write_text(f'name = "hello"\n\n[release]\ncpu = "{level}"\n')
            old = f"error: this program needs a newer processor ({level})\n"
            expected = (0, "new\n", "") if needed <= processor_flags() else (101, "", old)
            check(f"built for {level}", expected, hello, "run", "--release")
            check(f"debug is not built for {level}", (0, "new\n", ""), hello, "run")
        settings.write_text('name = "hello"\n\n[release]\ncpu = "haswell"\n')
        unknown = (
            "error: this processor is not known\n\n  astry.toml:4:7\n"
            '  4 | cpu = "haswell"\n    |       ^^^^^^^^^\n'
            '\n  fix\n    `cpu` is `"x86-64"`, `"x86-64-v2"`, `"x86-64-v3"`, `"x86-64-v4"`, or\n'
            '    `"x86-64-dynamic"`.\n\n\n1 error\n'
        )
        check("unknown processor", (1, "", unknown), hello, "run", "--release")

        settings.write_text('name = "hello"\n')
        (hello / "src/parts").mkdir()
        (hello / "src/parts/one.ay").write_text("use parts/two\npub fn Go( ) i32{two::go()}\n")
        (hello / "src/parts/two.ay").write_text("pub fn go() i32 { 7 } // seven")
        (hello / "src/main.ay").write_text(
            'use parts/one\nfn main(){let a=1;println("{}",one::Go()+a)}\n'
        )
        wrong = (
            "advice: the name of a function is written in small letters with `_` between words\n"
            "\n  src/parts/one.ay:2:8\n  2 | pub fn Go( ) i32{two::go()}\n    |        ^^\n\n"
            "  why\n    The form of a name shows what it is: `move_player` is a function,\n"
            "    `MAX_SPEED` is a constant, and `PlayerState` is a type. `astry format`\n"
            "    does not change names, because other programs can use them.\n\n"
            "  fix\n    Call it `go`:\n\n"
            "    2 - pub fn Go( ) i32{two::go()}\n    2 + pub fn go( ) i32{two::go()}\n\n\n"
            "advice: the spaces here do not follow the style\n"
            "\n  src/parts/one.ay:2:12\n  2 | pub fn Go( ) i32{two::go()}\n    |            ^\n\n"
            "  fix\n    Write it this way:\n\n"
            "    2 - pub·fn·Go(·)·i32{two::go()}\n    2 + pub·fn·Go()·i32·{·two::go()·}\n\n\n"
        )
        missing = (
            "advice: an empty line is missing here\n"
            "\n  src/parts/one.ay:2:1\n  2 | pub fn Go( ) i32{two::go()}\n    | ^^^\n\n"
            "  why\n    All Astry code has one style, so code from others is as easy to read as\n"
            "    your own. `astry format` makes this change for you.\n\n"
            "  fix\n    Add it:\n\n    2 + \n\n\n"
        )
        shown = missing + wrong + "error: 3 places in 1 file to change\n"
        check("format checks", (1, "", shown), hello, "format", "--check", "src/parts/one.ay")
        one = (hello / "src/parts/one.ay").read_text()
        found.append(("checks change nothing", "use parts/two\npub fn Go( ) i32{two::go()}\n", one))
        check("format one file", (0, "", "Formatted 1 of 1 file in TIME\n"), hello, "format", "src/parts/one.ay")
        check("format", (0, "", "Formatted 2 of 3 files in TIME\n"), hello, "format")
        check("format again", (0, "", "Formatted 0 of 3 files in TIME\n"), hello, "format")
        right = "Checked 1 file in TIME\n"
        check("format checks after", (0, "", right), hello, "format", "src/main.ay", "--check")
        fast = "error: `--fast` is not an option of `format`" + see
        check("format option", (1, "", fast), hello, "format", "--fast")
        texts = [
            "use parts/one\n\nfn main() {\n    let a = 1\n    println(\"{}\", one::Go() + a)\n}\n",
            "use parts/two\n\npub fn Go() i32 { two::go() }\n",
            "pub fn go() i32 { 7 } // seven\n",
        ]
        written = [
            (hello / "src" / name).read_text() for name in ("main.ay", "parts/one.ay", "parts/two.ay")
        ]
        found.append(("formatted files", texts, written))
        lines = (
            "fn sum(a i32, b i32) i32 {\n    let c = a +\n        b\n    c * a +\n    c * b\n}\n\n"
            "fn main() { _ = sum(1, 2) }\n"
        )
        (hello / "src/main.ay").write_text(lines.replace("\n    c * b", "\n        c * b"))
        run(compiler, hello, "format", "src/main.ay")
        found.append(("lines of a calculation", lines, (hello / "src/main.ay").read_text()))
        for title, before, after in READABLE:
            (hello / "src/main.ay").write_text(before)
            code, _, _ = run(compiler, hello, "format", "src/main.ay")
            found.append((title, (0, after), (code, (hello / "src/main.ay").read_text())))
            code, _, _ = run(compiler, hello, "format", "src/main.ay", "--check")
            found.append((title + " again", 0, code))
        (hello / "src/main.ay").write_text("use parts/one\nfn main(){one::Go()}\n")
        (hello / "src/parts/extra.ay").write_text("use parts/two\npub fn  extra() i32 { two::go() }\n")
        for folder in ("more/inner", "more/target", "more/.hidden", "empty"):
            (hello / folder).mkdir(parents=True)
        for name in ("more/a.ay", "more/inner/b.ay", "more/target/c.ay", "more/.hidden/d.ay"):
            (hello / name).write_text("fn  main() { }\n")
        (hello / "more/text.txt").write_text("fn  main() { }\n")
        (hello / "more/inner/again").symlink_to("..")
        code, _, shown = run(compiler, hello, "format", "--check", "src/", "more")
        found.append(("format checks folders", (1, "error: 8 places in 7 files to change"), (code, shown.splitlines()[-1])))
        check("format folders", (0, "", "Formatted 5 of 7 files in TIME\n"), hello, "format", "src/", "more", "more/a.ay")
        check("format folders again", (0, "", "Formatted 0 of 7 files in TIME\n"), hello, "format", "./src", "more/")
        kept = [(hello / name).read_text() for name in ("more/target/c.ay", "more/.hidden/d.ay", "more/text.txt")]
        found.append(("files that stay", ["fn  main() { }\n"] * 3, kept))
        none = "error: there is no `.ay` file in `empty`\n"
        check("format an empty folder", (1, "", none), hello, "format", "empty")
        (hello / "more/a.ay").write_text("fn  main() { }\n")
        (hello / "more/inner/b.ay").write_text("fn (\n")
        code, _, _ = run(compiler, hello, "format", "more")
        found.append(("a syntax error changes no file", (1, "fn  main() { }\n"), (code, (hello / "more/a.ay").read_text())))
        (hello / "src/parts/extra.ay").unlink()
        (hello / "src/main.ay").write_text(CHOICES)
        for words in ("1 7", "1 8", "1 85", "1 84", "2 7", "2 100", "3 200", "3 201", "4 9", "4 10", "4 11", "5 0", "5 3"):
            debug = run(compiler, hello, "run", "src/main.ay", "--", *words.split())
            fast = run(compiler, hello, "run", "src/main.ay", "--release", "--", *words.split())
            found.append((f"both sides of an if: {words}", debug, fast))
        (hello / "src/main.ay").write_text(LOOPS)
        for words in (
            "1 0", "1 2147483639", "1 2147483640", "1 2147483647", "2 0", "2 250", "2 251", "3 0", "3 1", "3 8",
            "3 9", "4 7", "4 8", "5 3", "5 4", "6 0", "6 8", "6 9", "7 0", "7 9",
        ):
            debug = run(compiler, hello, "run", "src/main.ay", "--", *words.split())
            fast = run(compiler, hello, "run", "src/main.ay", "--release", "--", *words.split())
            found.append((f"checks before a loop: {words}", debug, fast))
        (hello / "src/main.ay").write_text(INSIDE)
        (hello / "src/rules.ay").write_text(RULES)
        for words in (
            "1 5", "1 0", "1 2147483600", "1 2147483647", "2 8", "2 9", "3 0", "3 2147483640",
            "4 0", "4 2147483647", "5 0", "5 1", "6 1", "6 0", "7 1",
            "7 0", "7 2147483640", "7 2147483647", "8 7", "8 8", "8 9",
            "9 0", "9 5", "9 2147483640", "9 2147483647",
            "10 0", "10 4", "10 5", "11 5", "11 7",
        ):
            debug = run(compiler, hello, "run", "src/main.ay", "--", *words.split())
            fast = run(compiler, hello, "run", "src/main.ay", "--release", "--", *words.split())
            found.append((f"small functions in a loop: {words}", debug, fast))
        other = run(compiler, hello, "run", "src/main.ay", "--release", "--", "6", "0")
        (hello / "src/main.ay").write_text(HANDS)
        debug = run(compiler, hello, "run", "src/main.ay")
        fast = run(compiler, hello, "run", "src/main.ay", "--release")
        found.append(("arrays that change hands", debug, fast))
        (hello / "src/main.ay").write_text(CHOSEN)
        for words in (
            "1 5", "1 0", "1 2147483640", "1 2147483647", "2 3", "2 2147483600", "3 4", "4 2",
            "4 2147483647", "5 3", "5 9", "6 1", "6 2147483647", "7 5", "7 2147483640", "8 4", "8 0",
        ):
            debug = run(compiler, hello, "run", "src/main.ay", "--", *words.split())
            fast = run(compiler, hello, "run", "src/main.ay", "--release", "--", *words.split())
            found.append((f"lambdas in a loop: {words}", debug, fast))
        (hello / "src/main.ay").write_text(ITSELF)
        for words in (
            "1 -5", "1 0", "1 20", "2 1", "2 15", "3 -1", "3 1000", "3 65535", "3 65536", "4 -3",
            "4 3", "4 12", "5 13", "5 14", "6 0", "6 9", "7 1", "7 5", "7 9", "8 1", "8 2", "8 9",
        ):
            debug = run(compiler, hello, "run", "src/main.ay", "--", *words.split())
            fast = run(compiler, hello, "run", "src/main.ay", "--release", "--", *words.split())
            found.append((f"a function that calls itself: {words}", debug, fast))
        (hello / "src/main.ay").write_text(ROWS)
        for words in (
            "1 99", "1 0", "1 36", "2 98", "2 11", "3 99", "3 20", "4 99", "4 5", "5 99", "5 0",
            "5 33", "6 99", "6 3", "7 99", "7 35",
        ):
            debug = run(compiler, hello, "run", "src/main.ay", "--", *words.split())
            fast = run(compiler, hello, "run", "src/main.ay", "--release", "--", *words.split())
            found.append((f"one check after a loop: {words}", debug, fast))
        (hello / "src/main.ay").write_text(SUMS)
        for words in (
            "1 0", "1 2147483647", "1 2147483437", "1 2147483438", "2 0", "2 2147483647",
            "2 2147483400", "3 0", "4 1", "4 2", "4 2147483647", "4 2147483646", "5 1", "5 27",
            "5 97", "5 159487", "5 4294967295", "5 1431655765", "5 0",
        ):
            debug = run(compiler, hello, "run", "src/main.ay", "--", *words.split())
            fast = run(compiler, hello, "run", "src/main.ay", "--release", "--", *words.split())
            found.append((f"sums and several checks: {words}", debug, fast))
        found.append(("a stop inside a small function names its file", "src/rules.ay:" in str(other), True))
        (hello / "src/main.ay").write_text(SLOW)
        usual = (hello / "astry.toml").read_text()
        names = ("loop_overflow", "round_overflow", "float_sum", "while_index")
        silent = "\n[advice]\n" + "".join(f"{name} = false\n" for name in names)
        (hello / "astry.toml").write_text(usual + silent)
        check("advice is turned off", (0, "", right), hello, "check")
        check("advice is turned off for a file", (0, "", right), hello, "check", "src/main.ay")
        (hello / "astry.toml").write_text(usual + silent.replace("float_sum = false", "float_sum = true"))
        code, _, shown = run(compiler, hello, "check")
        found.append(("one advice stays", (0, 1, True), (code, shown.count("advice: "), "one number at a time" in shown)))
        (hello / "astry.toml").write_text(usual)
        variants = "enum Key { Escape, left_shift, none }\n\nfn main() { }\n"
        (hello / "src/main.ay").write_text(variants)
        code, _, shown = run(compiler, hello, "format", "src/main.ay", "--check")
        helps = [line for line in shown.splitlines() if "Call it" in line or "  1 + " in line]
        wanted = [
            "    Call it `LeftShift`:", "    1 + enum Key { Escape, LeftShift, none }",
            "    Call it `None`:",
            "    1 + enum Key { Escape, left_shift, None }",
        ]
        found.append(("names of variants", (1, wanted), (code, helps)))
        nested = "fn main() {\n    let v = <1, 2>\n    print(\"{}\", v.<v.<0> as usize - 1>)\n}\n"
        (hello / "src/main.ay").write_text(nested)
        shown = (
            "advice: this index holds another index and a calculation\n\n  src/main.ay:3:19\n"
            "  3 |     print(\"{}\", v.<v.<0> as usize - 1>)\n    |                   ^\n\n"
            "  why\n    The reader has to follow two indexes and a calculation at the same time.\n"
            "    A name for the inner value says what it is.\n\n"
            "  fix\n    Give the inner value a name with `let`.\n\n\n"
            "error: 1 place in 1 file to change\n"
        )
        check("nested index", (1, "", shown), hello, "format", "src/main.ay", "--check")
        (hello / "src/main.ay").write_text(nested.replace(" as usize - 1", " as usize").replace("<1, 2>", "<1, 0>"))
        code, _, _ = run(compiler, hello, "format", "src/main.ay", "--check")
        found.append(("nested index with a cast", 1, code))
        (hello / "src/main.ay").write_text(nested.replace("v.<0> as usize - 1", "v.len() - 1"))
        check("plain index", (0, "", right), hello, "format", "src/main.ay", "--check")
        (hello / "src/main.ay").write_text("fn main() {   let }\n")
        code, _, _ = run(compiler, hello, "format")
        found.append(("format with an error", 1, code))
        found.append(("file with an error", "fn main() {   let }\n", (hello / "src/main.ay").read_text()))
        old = top / "my old"
        old.mkdir()
        (old / "main.ay").write_text('fn main() { print("old\\n") }\n')
        (old / ".gitignore").write_text("keep\n")
        wrong_name = (
            "error: a project's name has up to 64 lowercase English letters, digits, and `_`, "
            "and begins with a letter, as in `my_old`"
        )
        check("new wrong name", (1, "", wrong_name + "\n"), top, "new", "My-Old")
        unfit = top / "é"
        unfit.mkdir()
        code, _, shown = run(compiler, unfit, "init")
        printing = top / "printing"
        printing.mkdir()
        (printing / "main.ay").write_text(
            "fn main() {\n"
            '    let s = "a" .. "b"\n'
            "    let n = 3\n"
            '    println("{s} {} {{}}", n + 1)\n'
            "    println(s)\n"
            "    println()\n"
            '    println("")\n'
            '    print("end")\n'
            '    eprintln("{s} {} {{}}", n + 1)\n'
            "    eprintln(s)\n"
            "    eprintln()\n"
            "}\n"
        )
        printed = "ab 4 {}\nab\n\n\nend"
        check("println", (0, printed, "ab 4 {}\nab\n\n"), printing, "run", "main.ay")
        check("println in release", (0, printed, "ab 4 {}\nab\n\n"), printing, "run", "main.ay", "--release")
        sizes = [0, 1, 127, 128, 129, 254, 255, 256, 257, 600]
        texts = ", ".join(f'"{chr(97 + i) * size}"' for i, size in enumerate(sizes))
        (printing / "long.ay").write_text(
            f"fn main() {{\n    let all = <{texts}>\n    for a in all {{\n        for b in all {{\n"
            '            println("{a}{b}{}{a}", 7)\n        }\n    }\n}\n'
        )
        lines = [chr(97 + i) * size for i, size in enumerate(sizes)]
        lines = "".join(f"{a}{b}7{a}\n" for a in lines for b in lines)
        check("long lines", (0, lines, ""), printing, "run", "long.ay")
        check("long lines in release", (0, lines, ""), printing, "run", "long.ay", "--release")
        (printing / "joined.ay").write_text(
            "use std/env\n\nfn loud(n i32) i32 { println(\"loud\") n }\n"
            "fn show(n i32, all i32<>) {\n"
            '    println("start")\n    print("a ")\n    println("{}", 100 / n)\n'
            '    println("{} {}", all.<n>, all.len())\n    println("{}", loud(n))\n'
            '    println("sum")\n    println("{}", i32::max - 2 + n)\n    println("done")\n}\n'
            "fn main() {\n    show(1, <5, 6>)\n"
            "    match env::args().len() { 0 -> show(0, <5>), 1 -> show(4, <5>), _ -> "
            "show(3, <1, 2, 3, 4>) }\n}\n"
        )
        first = "start\na 100\n6 2\nloud\n1\nsum\n2147483646\ndone\nstart\n"
        stops = [
            ("this divides by zero", "a ", []),
            ("this index is outside this dynamic array", "a 25\n", ["x"]),
            ("this result does not fit in `i32`", "a 33\n4 4\nloud\n3\nsum\n", ["x", "y"]),
        ]
        for message, more, words in stops:
            for mode in [], ["--release"]:
                ended, output, error = run(
                    compiler, printing, "run", "joined.ay", *mode, "--", *words
                )
                found.append((
                    f"joined prints, {message}", (101, first + more, f"error: {message}"),
                    (ended, output, error.splitlines()[0]),
                ))
        (printing / "own.ay").write_text(
            'fn println(n i32) { print("own {n}\\n") }\nfn main() { println(1) }\n'
        )
        check("own println", (0, "own 1\n", ""), printing, "run", "own.ay")
        (printing / "wrong.ay").write_text(
            "fn main() {\n    println(<1>)\n    println(\"{}\", <1>)\n"
            "    eprint(\"{}\", <1>)\n    print()\n    eprintln(\"{}\", <1>)\n}\n"
        )
        _, _, mistakes = run(compiler, printing, "check", "wrong.ay")
        messages = [line for line in mistakes.splitlines() if line.startswith("error")]
        found.append(("println mistakes", [
            "error: expected `str`, found `i32<>`", "error: `println` cannot show `i32<>`",
            "error: `eprint` cannot show `i32<>`", "error: expected 1 argument, found 0",
            "error: `eprintln` cannot show `i32<>`",
        ], messages))

        found.append(("init name", (1, True), (code, "does not fit" in shown)))
        check("init", (0, "", "Created astry.toml\n"), old, "init")
        written = [(old / name).read_text() for name in ("astry.toml", ".gitignore")]
        found.append(("init files", ['name = "my_old"\nmain = "main.ay"\n', "keep\n"], written))
        check("init run", (0, "old\n", ""), old, "run")
    return found


def library_results(compiler):
    found = []

    def check(name, wanted, folder, *words):
        found.append((name, wanted, run(compiler, folder, *words)))

    def build_c(folder, name, source, *options):
        (folder / f"{name}.c").write_text(source)
        command = ["clang", *options, str(folder / f"{name}.c"), "-o", str(folder / name)]
        subprocess.run(command, check=True, timeout=60)

    with tempfile.TemporaryDirectory() as start:
        top = Path(start) / "a, b"
        libs = top / "libs"
        (top / "src").mkdir(parents=True)
        libs.mkdir()
        build_c(libs, "libtwice.so", "int twice(int x) { return 2 * x; }\n", "-shared", "-fPIC")
        build_c(libs, "first.o", "int second(int); int first(int x) { return second(x) + 1; }\n", "-c")
        build_c(libs, "second.o", "int second(int x) { return 10 * x; }\n", "-c")
        for name in ("first", "second"):
            command = ["ar", "rcs", str(libs / f"lib{name}.a"), str(libs / f"{name}.o")]
            subprocess.run(command, check=True, timeout=60)
        settings = top / "astry.toml"
        both = 'second = "libs/libsecond.a"\nfirst = "libs/libfirst.a"\n'
        shared = 'twice = "libs/libtwice.so"\nm = "system"\n'
        settings.write_text(f'name = "app"\n\n[libraries]\n{both}{shared}')
        main = top / "src/main.ay"
        source = (
            "ext fn first(x i32) i32\next fn twice(x i32) i32\next fn floor(x f64) f64\n"
            'fn main() { println("{} {} {}", first(4), twice(21), floor(3.5)) }\n'
            "![test] fn works() { if twice(1) != 2 { _ = <1>.<2> } }\n"
        )
        main.write_text(source)
        wanted = (0, "41 42 3.0\n", "")
        check("libraries", wanted, top, "run")
        check("libraries below", wanted, top / "src", "run", "--release")
        check("libraries in tests", (0, "ok      works in TIME\n1 passed, 0 failed in TIME\n", ""), top, "test")
        check("build with libraries", (0, "", "Built target/debug/app in TIME\n"), top, "build")
        check("build elsewhere", (0, "", "Built app in TIME\n"), top, "build", "-o", "app")
        moved = Path(start) / "moved"
        top.rename(moved)
        for name in ("target/debug/app", "app"):
            found.append((f"moved {name}", wanted, run(moved / name, start)))
        moved.rename(top)

        missing = (
            "error: there is no C function `first`\n\n  src/main.ay:1:8\n"
            "  1 | ext fn first(x i32) i32\n    |        ^^^^^\n"
            "\n  fix\n    Check the name, it is not in the C library or in `twice`, `m`.\n\n\n"
            "1 error, nothing was built\n"
        )
        settings.write_text(f'name = "app"\n[libraries]\n{shared}')
        check("not in the libraries", (1, "", missing), top, "build")
        no_file = (
            "error: there is no file `../libs/no.a`\n\n  ../astry.toml:4:6\n"
            '  4 | no = "libs/no.a"\n    |      ^^^^^^^^^^^\n\n\n1 error, nothing was built\n'
        )
        settings.write_text(f'name = "app"\n[libraries]\n{both}no = "libs/no.a"\n'.replace(both, "\n"))
        check("no library file", (1, "", no_file), top / "src", "run")
        check("check needs no library", (0, "", "Checked 1 file in TIME\n"), top, "check")
        not_installed = (
            "error: the library `astry-no` is not installed\n\n  astry.toml:3:12\n"
            '  3 | astry-no = "system"\n    |            ^^^^^^^^\n'
            "\n  fix\n    Install it with its files for development, or write the path of a file.\n\n\n"
            "1 error, nothing was built\n"
        )
        settings.write_text('name = "app"\n[libraries]\nastry-no = "system"\n')
        check("not installed", (1, "", not_installed), top, "run")
        settings.write_text(f'name = "app"\n[libraries]\nfirst = "libs/libfirst.a"\n{shared}')
        code, _, shown = run(compiler, top, "build")
        needs = "error: a library needs functions of another library, add that one to `[libraries]` too"
        found.append(("needs another", (1, True, True), (code, "second" in shown, needs in shown)))
    return found


def fixes_in(shown):
    """The changed lines of each help: what to remove, by line, and what to write."""
    fixes = []
    for line in shown.splitlines():
        row = re.match(r" +(\d+) ([-+]) (.*)", line)
        if line in ("  fix", "  or"):
            fixes.append(({}, {}))
        elif row and fixes:
            fixes[-1][row[2] == "+"][int(row[1])] = row[3]
    return fixes


def fix_results(compiler):
    """Applies each fix, and checks that the code means the same when it stands on one line."""
    cases = [
        ("n = 5", "-a", ["n = 5; -a", "n = (5 - a)"]),
        ("g(b)", "(a)", ["g(b); (a)", "g(b)(a)"]),
        ("o = a == b * 2", "-c * 3 + d", ["o = a == b * 2; -c * 3 + d", "o = a == (b * 2 - c * 3) + d"]),
        ("n = a", "/* b */ -c", []),
        ("n = a /* b", "c */ -d", []),
        ("n = a", "-b /* c */", []),
        ("f(b)", "-a", ["f(b); -a", "f(b) - a"]),
        ("r(b)", "[0]", ["r(b); [0]", "r(b)[0]"]),
        ("n = a // why", "// more\n-b", ["n = a; -b", "n = (a - b)"]),
    ]
    start = (
        "fn f(n i32) i32 { n } fn g(n i32) fn(i32) i32 { f } fn r(n i32) i32[2] { [n, 2] } "
        "fn main() { _ = t(1) } fn t(b i32) i32 { let a = 1 let c = 1 let d = 1 let o = true let n = a"
    )
    found = []
    with tempfile.TemporaryDirectory() as folder:
        file = Path(folder, "main.ay")

        def tree(code, command="parse"):
            file.write_text(code)
            return run(compiler, folder, command, "main.ay")

        def places_gone(text):
            return re.sub(r"\b\d+:\d+ ?", "", text)

        for first, second, wanted in cases:
            lines = f"{start}\n{first}\n{second}\n}}".split("\n")
            code, _, shown = tree("\n".join(lines), "check")
            fixes = fixes_in(shown)
            found.append((f"fixes for {second!r}", (1, 2), (code, len(fixes))))
            if not wanted:
                shows_join = bool(fixes[-1][0] or fixes[-1][1])
                found.append((f"no lines for {second!r}", False, shows_join))
                continue
            for number, (removed, added) in enumerate(fixes):
                same = all(lines[at - 1] == text for at, text in removed.items())
                fixed = {at: text for at, text in enumerate(lines, 1) if at not in removed} | added
                fixed = [text for _, text in sorted(fixed.items())]
                collapsed = " ".join(text.split("//")[0].strip() for text in fixed)
                apart, together = tree("\n".join(fixed)), tree(collapsed)
                name = f"fix {number + 1} for {second!r}"
                found.append((name, (True, 0, 0), (same, apart[0], together[0])))
                meant = places_gone(tree(f"{start} {wanted[number]} }}")[1])
                found.append((name, (meant, meant), (places_gone(apart[1]), places_gone(together[1]))))
    return found


def callback_results(compiler):
    program = """ext fn pthread_create(thread ^u64, how raw ^u8, start Work, p raw ^u8) i32
ext fn pthread_join(thread u64, result raw ^raw ^u8) i32
type Work = raw fn(p raw ^u8) raw ^u8
fn deep(n i64) i64 { let a i64[8, n] if n < 0 { 0 } else { deep(n + 1) + a[1] } }
out fn work(p raw ^u8) raw ^u8 {
    for i in 0..2000 { unsafe { let m = alloc i64<4> m.<0..4> = 3 m.<1> += 1 free m } }
    None
}
out fn sink(p raw ^u8) raw ^u8 { println("{}", deep(1)) None }
fn start(f Work) u64 { let t u64 = 0 _ = unsafe { pthread_create(&t, None, f, None) } t }
fn main() {
    let all = <start(work), start(work), start(work), start(work)>
    _ = work(None)
    for t in all { _ = unsafe { pthread_join(t, None) } }
    println("fine")
    _ = unsafe { pthread_join(start(sink), None) }
}
"""
    empty = """type Call = raw fn(n i32) i32
out fn plus(n i32) i32 require { n > 0 } { n + 1 }
fn main() {
    let f Call = plus
    println("{}", unsafe { f(1) })
    if f == plus { f = FIRST }
    println("{}", unsafe { f(1) })
}
const FIRST Call = None
"""
    broken = """out fn plus(n i32) i32 require { n > 0 } { n + 1 }
fn main() { let f = plus unsafe { _ = f(0) } }
"""
    found = []
    with tempfile.TemporaryDirectory() as folder:
        for name, text, wanted in (
            ("threads", program, (101, "fine\n",
             "error: calls are nested too deeply here\n  main.ay:4:60\n")),
            ("None", empty, (101, "2\n",
             "error: this function pointer is `None`, so it cannot be called\n  main.ay:7:28\n")),
            ("require", broken, (101, "",
             "error: this call breaks the `require` at main.ay:1:24\n  main.ay:1:8\n")),
        ):
            Path(folder, "main.ay").write_text(text)
            found.append((f"callbacks: {name}", wanted, run(compiler, folder, "run", "main.ay")))
        for name, room in ("small", 1), ("large", 250000):
            Path(folder, "main.ay").write_text(
                "fn deep(n i32) i32 {\n    let room i32[%d, 0]\n    room[0] = n\n"
                "    if n == 0 { 0 } else { deep(n - 1) + room[(n %% %d) as usize] }\n}\n"
                'fn main() { println("{}", deep(100000000)) }\n' % (room, room)
            )
            deep = (101, "", "error: calls are nested too deeply\n")
            found.append((f"deep calls: {name}", deep, run(compiler, folder, "run", "main.ay", "--release")))
    return found


def generic_results(compiler):
    found = []
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        source = root / "main.ay"
        (root / "values.ay").write_text("pub fn first[A, B](a own A, b B) A { a }\n")
        source.write_text("""use values
fn identity[T](value T) T { value }
fn shadow(identity i32[2]) i32 { identity[0] }
struct Box[T] { value T }
enum Result[T, E] { ok(T), error(E), other { value T } }
apply Box[T] {
    fn new(value own T) Box[T] { Box[T] { value } }
}
fn main() {
    let a i32[2] = [1, 2]
    let b = identity[i32](a[1])
    let c = Box[Box[i32]]::new(Box[i32] { 1 })
    let d = Result[i32, str]::other { value = 1 }
    let x = values::first[str, i32]("text", 1)
    let items Box[i32][4, c.value]
}
""")
        code, tree, error = run(compiler, folder, "parse", "main.ay")
        found.append(("parse generics", (0, ""), (code, error)))
        for node, count in (("TypeParameters", 5), ("TypeArguments 0", 8),
                            ("TypeArguments 1", 1), ("ArrayIndex", 2)):
            found.append((f"generic AST {node}", count, tree.count("(" + node + " ")))
        code, _, error = run(compiler, folder, "check", "main.ay")
        found.append(("generic types", (0, "Checked 2 files in TIME\n"), (code, error)))
        (root / "bags.ay").write_text("""pub enum Option[T] { some(T), none }
pub struct Bag[T] { items T<> }

apply Bag[U] {
    fn new() Bag[U] { Bag[U] { <> } }
    fn add(self ^Bag[U], value own U) { self^.items.push(value) }
    fn take(self ^Bag[U]) Option[U] {
        if self^.items.len() == 0 { return Option[U]::none }
        Option[U]::some(self^.items.pop())
    }
}

apply Option[T] {
    fn present(self Option[T]) bool {
        match self {
            Option[T]::some(_) -> true,
            Option[T]::none -> false
        }
    }
}
""")
        source.write_text("""use bags
fn single[T](value own T) bags::Bag[T] {
    let bag = bags::Bag[T]::new()
    bag.add(value)
    bag
}
fn main() {
    let a = single[i32](7)
    let b = single[str]("hello")
    let c = single[bags::Bag[i32]](a)
    match c.take() {
        bags::Option[bags::Bag[i32]]::some(inner) -> println("{}", inner.items.<0>),
        _ -> { }
    }
    match b.take() {
        bags::Option[str]::some(text) -> println("{}", text),
        _ -> { }
    }
    println("{}", b.take().present())
}
""")
        for mode in ([], ["--release"]):
            result = run(compiler, folder, "run", "main.ay", *mode)
            found.append((f"generic collections {mode}", (0, "7\nhello\nfalse\n", ""), result))
        code, _, error = run(compiler, folder, "format", "bags.ay")
        found.append(("format generic declarations", (0, True),
                      (code, "apply Bag[U]" in (root / "bags.ay").read_text())))
        source.write_text("""struct Cell[T] { value T }
enum Choice[T] { yes { value T }, no }
apply Cell[T] {
    fn new(value own T) Cell[T] { Cell[T] { value } }
}
apply Cell[X] {
    fn set(self ^Cell[X], value own X) { self^.value = value }
}
fn main() {
    let make = Cell[str]::new
    let x = make("hello")
    x.set("test")
    let y = Choice[str]::yes { value = x.value }
    match y {
        Choice[str]::yes { value } -> println("{}", value),
        _ -> { }
    }
    println("{} {}", Cell[str]::size, Cell[i32]::size)
}
""")
        result = run(compiler, folder, "run", "main.ay")
        found.append(("generic record, layouts and constructor value",
                      (0, "test\n16 4\n", ""), result))
        for methods, message in (
            ("operator ==(a Key, b Key) bool { true }", "has no `hash`"),
            ("fn hash(self Key) u64 { 0 }", "`==` does not work on `Key`"),
            ("fn hash(self Key) i32 { 0 } operator ==(a Key, b Key) bool { true }",
             "expected `u64`, found `i32`"),
            ("operator ==(a Key, b Key) i32 { 0 }", "equality must return `bool`"),
            ("operator ==(a Key, b i32) bool { true }", "equality takes two values of the same type"),
        ):
            source.write_text("use std/collections { Set }\npub struct Key { id i32 }\n"
                              f"apply Key {{ {methods} }}\nfn main() {{ _ = Set[Key]::new() }}\n")
            code, _, error = run(compiler, folder, "check", "main.ay")
            found.append((methods, (1, True), (code, message in error)))
        for text, message in (
            ("struct Box[T] { x T } fn main() { _ = Box { 1 } }", "write explicit type arguments"),
            ("enum O[T] { some(T) } fn main() { _ = O[i32, str]::some(1) }", "expected 1 type argument"),
            ("struct Box[T] { x T } apply Box[A, B] {}", "expected 1 type parameter"),
            ("struct Box[T] { x T } fn main() { let x Box[str] = Box[i32] { 1 } }",
             "expected `Box[str]`, found `Box[i32]`"),
            ("struct Loop[T] { x Loop[T] } fn main() { let x Loop[i32] }", "would contain itself"),
        ):
            source.write_text(text)
            code, _, error = run(compiler, folder, "check", "main.ay")
            found.append((text, (1, True), (code, message in error)))

        for text, message in (
            ("fn f[]() {}", "expected a type parameter"),
            ("enum Choice[A B] {}", "expected `,` or `]`"),
            ("apply Box[123] {}", "expected a type parameter"),
            ("struct Pair[A, A] {}", "duplicate type parameter"),
            ("fn f[T]() {} fn main() { f[]() }", "expected a type argument"),
            ("struct Box[T] {} fn f(a Box[i32) {}", "expected `,` or `]`"),
        ):
            source.write_text(text)
            code, _, error = run(compiler, folder, "parse", "main.ay")
            found.append((text, (1, True), (code, message in error)))
        source.write_text("""use values
fn id[T](value own T) T { value }
fn relay[U](x own U) U { id[U](x) }
fn count[T](value T, n i32) T {
    if n == 0 { return value }
    count[T](value, n - 1)
}
fn main() {
    let f = id[i64]
    let x = values::first[i32, str](id[i32](7), "unused")
    println("{} {} {}", count[i32](relay[i32](x), 2), f(9), relay[str]("hello"))
}
""")
        for mode in ([], ["--release"]):
            result = run(compiler, folder, "run", "main.ay", *mode)
            found.append((f"explicit generic calls {mode}", (0, "7 9 hello\n", ""), result))

        for call, message in (
            ("id(1)", "write explicit type arguments"),
            ("id[i32, str](1)", "expected 1 type argument"),
            ('id[i32]("hello")', "expected `i32`, found `str`"),
            ('id[str]("hello")', "is only lent to this function"),
            ("id[Missing](1)", "`Missing` does not exist"),
            ("broken[i32](1)", "`unknown` does not exist"),
        ):
            source.write_text("fn id[T](v T) T { v }\nfn broken[T](v T) T { unknown }\n"
                              f"fn main() {{ _ = {call} }}\n")
            code, _, error = run(compiler, folder, "check", "main.ay")
            found.append((call, (1, True), (code, message in error)))
    return found


def apply_results(compiler):
    files = {
        "point.ay": "pub struct Point { x i32, names str<> }\n"
        "apply Point { fn new(x i32) Point { Point { x, <\"a\"> } }\n"
        "fn drop(self ^Point) { println(\"end {}\", self^.x) } }\n",
        "more.ay": "use point\napply Point { fn grow(self ^Point) { self^.x = self^.next() }\n"
        "pri fn next(self Point) i32 { self.x + 1 } }\n",
        "node.ay": "struct Point { x i32 }\napply Point { fn next(self Point) i32 { self.x * 100 } }\n"
        "pub fn node() i32 { let p = Point { 2 } p.next() }\n",
        "main.ay": "use point\nuse more\nuse node\n"
        "apply Point { fn both(self Point) i32 { self.x + node::node() } }\n"
        "fn main() { let p = Point::new(4) p.grow() println(\"{}\", p.both()) }\n",
    }
    found = []
    with tempfile.TemporaryDirectory() as folder:
        for name, text in files.items():
            Path(folder, name).write_text(text)
        for mode in ([], ["--release"]):
            result = run(compiler, folder, "run", "main.ay", *mode)
            found.append((f"apply in other files {mode}", (0, "205\nend 5\n", ""), result))
    return found


def io_results(compiler):
    found = []
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        # Implicit and explicit std/io must both ignore the local io.ay.
        (root / "io.ay").write_text("this file should never be parsed")
        (root / "helper.ay").write_text(
            'pub fn greet(name str) { io::println("Hello {name}") }\n'
        )
        (root / "main.ay").write_text(
            'use helper\nuse std/io as console\n'
            'fn main() {\n'
            '    greet(input("Name: "))\n'
            '    loop {\n'
            '        match console::read(STDIN) {\n'
            '            LineResult::ok(line) -> println("[{line}]"),\n'
            '            LineResult::eof -> { break },\n'
            '            LineResult::failed -> eprintln("failed")\n'
            '        }\n'
            '    }\n'
            '}\n'
        )
        # Include NUL, multibyte UTF-8 and a final line without LF.
        line = "é🚀".encode() * 1000 + b"\0end"
        data = b"Ada\r\n\n" + line + b"\nlast\r"
        expected = (0, b"Name: Hello Ada\n[]\n[" + line + b"]\n[last\r]\n", b"")
        for mode in ([], ["--release"]):
            result = subprocess.run(
                [compiler, "run", "main.ay", *mode], cwd=root, capture_output=True,
                input=data, timeout=60,
            )
            found.append((f"standard io {mode}", expected,
                          (result.returncode, result.stdout, result.stderr)))
            invalid = subprocess.run(
                [compiler, "run", "main.ay", *mode], cwd=root, capture_output=True,
                input=b"Ada\n\xed\xa0\x80\n", timeout=60,
            )
            found.append((f"invalid UTF-8 input {mode}", (101, True),
                          (invalid.returncode, b"these bytes are not valid UTF-8" in invalid.stderr)))
        (root / "main.ay").write_text(
            'use std/io\nfn println() { io::println("local") }\nfn main() { println() flush() }\n'
        )
        found.append(("explicit io", (0, "local\n", ""), run(compiler, folder, "run", "main.ay")))

        (root / "main.ay").write_text(
            'fn main() {\n'
            '    if STDIN != 0 or io::STDIN != STDIN { println("unexpected STDIN") }\n'
            '    if not io::write(STDOUT, "Hello") { println("failed STDOUT") }\n'
            '    _ = io::write(io::STDOUT, " {literal}\\0")\n'
            '    if not write(STDERR, "warning") { println("failed STDERR") }\n'
            '    if io::write(-1, "x") { println("unexpected success") }\n'
            '    if write(STDOUT, "") { _ = write(io::STDERR, "!") }\n'
            '}\n'
        )
        for mode in ([], ["--release"]):
            found.append((f"literal write {mode}", (0, "Hello {literal}\0", "warning!"),
                          run(compiler, folder, "run", "main.ay", *mode)))
        (root / "main.ay").write_text(
            'use std/process\n'
            'ext fn puts(text ^const u8) i32\n'
            'ext fn write(fd i32, bytes raw ^const u8, count u64) i64\n'
            'ext fn fwrite(bytes raw ^const u8, size u64, count u64, file raw ^u8) u64\n'
            'fn next() i32 { println("next") 5 }\n'
            'fn main() {\n'
            '    print("a ")\n'
            '    println("{} {}", next(), 1.5)\n'
            '    let text = "from C".to_c()\n'
            '    _ = puts(&text.<0>)\n'
            '    println("b")\n'
            '    _ = process::run(<"echo", "c">)\n'
            '    println()\n'
            '    _ = io::write(STDOUT, "d\\n")\n'
            '    eprintln("e")\n'
            '    println("f")\n'
            '    if args_end().len() > 0 { println("g") }\n'
            '}\n'
            'fn args_end() str { "x" }\n'
        )
        for mode in ([], ["--release"]):
            subprocess.run([compiler, "build", "main.ay", "-o", "order", *mode], cwd=root,
                           check=True, capture_output=True, timeout=60)
            result = subprocess.run([root / "order"], stdout=subprocess.PIPE,
                                    stderr=subprocess.STDOUT, timeout=60)
            found.append((f"order of output {mode}",
                          (0, b"a next\n5 1.5\nfrom C\nb\nc\n\nd\ne\nf\ng\n"),
                          (result.returncode, result.stdout)))
        for last in ("", 'eprintln("y")'):
            (root / "main.ay").write_text(f'fn main() {{ println("x") {last} }}\n')
            subprocess.run([compiler, "build", "main.ay", "-o", "full"], cwd=root,
                           check=True, capture_output=True, timeout=60)
            with open("/dev/full", "w") as full:
                result = subprocess.run([root / "full"], stdout=full, stderr=subprocess.PIPE,
                                        timeout=60)
            found.append((f"full disk {last}", (101, True),
                          (result.returncode, b"cannot write to standard output" in result.stderr)))
        (root / "main.ay").write_text(
            'fn main() {\n'
            '    match io::read(-1) { LineResult::failed -> println("failed"), _ -> { } }\n'
            '    match io::read(io::STDIN) { LineResult::ok(s) -> println(s), _ -> { } }\n'
            '    match read_line() { LineResult::ok(s) -> println(s), _ -> { } }\n'
            '    match read(STDIN) { LineResult::eof -> println("eof"), _ -> { } }\n'
            '}\n'
        )
        result = subprocess.run(
            [compiler, "run", "main.ay"], cwd=root, capture_output=True,
            input=b"first\r\nsecond", timeout=60,
        )
        found.append(("descriptor read", (0, b"failed\nfirst\nsecond\neof\n", b""),
                      (result.returncode, result.stdout, result.stderr)))

        for binding in ("native_read", "native_write"):
            (root / "main.ay").write_text(f"fn main() {{ _ = io::{binding} }}\n")
            code, _, errors = run(compiler, folder, "check", "main.ay")
            found.append((f"private {binding} binding", (1, True),
                          (code, f"`{binding}` is private in `std/io`" in errors)))

        (root / "io.ay").write_text('pub fn label() str { "local" }')
        (root / "math.ay").write_text('pub fn twice(x i32) i32 { x * 2 }')
        (root / "main.ay").write_text(
            'use { io, math, std/io as console, std/math as numbers }\n'
            'fn main() { console::println("{} {} {}", io::label(), math::twice(3), numbers::gcd(6, 9)) }\n'
        )
        found.append(("local and standard modules", (0, "local 6 3\n", ""),
                      run(compiler, folder, "run", "main.ay")))
        (root / "std").mkdir()
        (root / "std" / "missing.ay").write_text("pub const value = 1")
        (root / "main.ay").write_text("use std/missing\nfn main() { }\n")
        code, _, errors = run(compiler, folder, "check", "main.ay")
        found.append(("reserved std namespace", (1, True),
                      (code, "no standard module named `std/missing`" in errors)))
    return found


def fs_results(compiler):
    found = []
    source = Path(__file__).parent / "fixtures" / "filesystem.ay"
    data = bytes(range(256)) * 40
    for mode in ([], ["--release"]):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "main.ay").write_bytes(source.read_bytes())
            (root / "binary").write_bytes(data)
            (root / "alias").hardlink_to(root / "binary")
            (root / "link").symlink_to("binary")
            (root / "invalid").mkdir()
            (root / "invalid" / os.fsdecode(b"\xff")).touch()
            result = run(compiler, folder, "run", "main.ay", *mode)
            found.append((f"filesystem {mode}", (0, str(root.resolve()) + "\n", ""), result))
            duplicate = root / "duplicate"
            found.append((f"file copy {mode}", True, duplicate.exists() and duplicate.read_bytes() == data))
            copy = root / "copy"
            found.append((f"binary contents {mode}", True, copy.exists() and copy.read_bytes() == data))
    return found


def argument_results(compiler):
    found = []
    source = """use std/env

fn main(args str<>) i32 {
    println(env::program())
    let first = env::args()
    first.clear()
    let second = env::args()
    if args.len() != second.len() { return 1 }
    for i in 0..args.len() {
        if args.<i> != second.<i> { return 2 }
        println("[{}]", args.<i>)
    }
    0
}
"""
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        for mode in ([], ["--release"]):
            def build(code):
                (root / "main.ay").write_text(code)
                subprocess.run([compiler, "build", "main.ay", "--emit-llvm", "-o", "app", *mode],
                               cwd=root, check=True, capture_output=True, timeout=60)

            def check(label, words, expected):
                result = subprocess.run(words, executable=root / "app", cwd=root,
                                        capture_output=True, timeout=10)
                found.append((f"{label} {mode}", expected,
                              (result.returncode, result.stdout, result.stderr)))

            build("fn main() {}\n")
            ir = (root / "app.ll").read_text()
            found.append((f"unused env {mode}", False, 'std/env::init' in ir))
            found.append((f"native entry {mode}", True, "define i32 @main(i32 %argc, ptr %argv)" in ir))
            found.append((f"finish output {mode}", True, 'call void @"std/io::flush"(' in ir))
            build("fn main(args str<>) i32 { println(args.len().to_str()) return 0 }\n")
            ir = (root / "app.ll").read_text()
            found.append((f"env init {mode}", True, 'call void @"std/env::init"(i32 %argc, ptr %argv)' in ir))
            found.append((f"legacy runtime symbols {mode}", False, "@astry_rt_" in ir))
            check("implicit empty args", ["app"], (0, b"0\n", b""))
            check("implicit args", ["app", "", "abc"], (0, b"2\n", b""))
            build(source)
            check("invocation name", ["custom name"], (0, b"custom name\n", b""))
            check("argument copies", ["alias", "", "two words", "héllo", "--"],
                  (0, "alias\n[]\n[two words]\n[héllo]\n[--]\n".encode(), b""))
            invalid = (101, b"", b"error: argument 2 is not valid UTF-8\n")
            check("invalid main argument", ["app", "good", b"\xff"], invalid)
            build("use std/env\nfn main() { _ = env::args() }\n")
            check("invalid env argument", ["app", "good", b"\xff"], invalid)
            build("use std/env\nfn main() { println(env::program()) }\n")
            check("invalid invocation", [b"\xff"], (101, b"", b"error: argument 0 is not valid UTF-8\n"))
            check("program alone", ["alias", b"\xff"], (0, b"alias\n", b""))
    return found


def process_results(compiler):
    found = []
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "main.ay").write_text(
            'use std/process\n'
            'fn main() {\n'
            '    if process::run(<"printenv", "ASTRY_PROCESS_TEST">) != 0 { return }\n'
            '    if process::run(<"printf", "%s", "$HOME * ; two  words">) != 0 { return }\n'
            '    process::exit(37)\n'
            '}\n'
        )
        for mode in ([], ["--release"]):
            result = subprocess.run(
                [compiler, "run", "main.ay", *mode], cwd=folder, capture_output=True,
                env={**os.environ, "ASTRY_PROCESS_TEST": "inherited value"}, timeout=60,
            )
            found.append((f"process arguments and exit {mode}", (37, b"inherited value\n$HOME * ; two  words", b""),
                          (result.returncode, result.stdout, result.stderr)))
    return found


def tracker_results(compiler):
    found = []
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        (root / "debug.ay").write_text("""ext fn memset(dest raw ^u8, byte i32, count usize) raw ^u8

fn main() {
    unsafe {
        let p = alloc u8<2>
        p.<0..2> = 0
        let q = &p.<1>
        _ = q.distance(p)
        _ = memset(p, 0, 2)
        _ = str::from_c(p)
        _ = p^
        resize p<4>
        free p
    }
}
""")
        for mode in ([], ["--release"]):
            subprocess.run([compiler, "build", "debug.ay", "--emit-llvm", "-o", "app", *mode],
                           cwd=root, capture_output=True, check=True, timeout=60)
            ir = (root / "app.ll").read_text()
            bodies = dict(re.findall(r'^define internal [^\n]*?@"([^"]+)"\([^\n]*\{\n(.*?)^\}',
                                     ir, re.M | re.S))
            tracker = "std/debug::address"
            found.append((f"tracker inclusion {mode}", not mode, tracker in bodies))
            for helper in ("allocate", "grow", "dispose", "transfer", "copy"):
                found.append((f"tracker {helper} {mode}", not mode, "std/debug::" + helper in bodies))
            hooks = ("allocate", "resize", "free", "place", "point", "fill", "scan", "initialize", "distance")
            found.append((f"legacy tracker symbols {mode}", False, "@astry_rt_" in ir))
            found.append((f"tracker shutdown {mode}", not mode, 'call void @"std/debug::leaks"()' in ir))
            if not mode:
                for operation in ("lock", "unlock"):
                    body = bodies["std/thread::" + operation]
                    found.append((f"native mutex {operation}", True, f"@pthread_mutex_{operation}(" in body))
                    found.append((f"mutex {operation} avoids tracking", False, '@"std/debug::' in body))
                for helper in ("report", "message", "write", "number"):
                    body = bodies["std/debug::" + helper]
                    found.append((f"diagnostic {helper} avoids string cleanup", False, "#drop" in body))
                for name, body in bodies.items():
                    if not name.startswith("std/debug::"):
                        continue
                    for hook in hooks:
                        found.append((f"{name} {hook}", False, f'@"std/debug::{hook}"(' in body))
                for helper, native in (("reserve", "mmap"), ("enable", "mprotect"), ("pages", "madvise")):
                    body = bodies["std/mem::" + helper]
                    found.append((f"virtual memory {helper}", True, f"@{native}(" in body))
                    for hook in hooks:
                        found.append((f"{helper} avoids {hook}", False, f'@"std/debug::{hook}"(' in body))
                for name in ("std/mem::resize", "std/mem::release"):
                    found.append((name, False, '@"std/debug::initialize"(' in bodies[name]))
            for hook in hooks:
                found.append((f"local debug.ay {hook} {mode}", not mode,
                              f'@"std/debug::{hook}"(' in bodies["debug::main"]))
            result = subprocess.run([root / "app"], cwd=root, capture_output=True, timeout=10)
            found.append((f"local debug.ay {mode}", (0, b""), (result.returncode, result.stderr)))
    return found


def embed_results(compiler):
    found = []
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        package = root / "src" / "views"
        package.mkdir(parents=True)
        main = root / "src" / "main.ay"
        main.write_text('use views/page\nfn main() { print(page::body) print(embed("end.txt")) }\n')
        (package / "page.ay").write_text('mod views/page\npub const body = embed("page.txt")\n')
        body = package / "page.txt"
        end = main.parent / "end.txt"
        data = 'héllo {name} "😀"\r\n\0'.encode()
        for mode in ([], ["--release"]):
            body.write_bytes(data)
            end.write_bytes(b"{}")
            subprocess.run([compiler, "build", "src/main.ay", "-o", "app", *mode],
                           cwd=root, check=True, capture_output=True, timeout=60)
            body.unlink()
            end.unlink()
            result = subprocess.run([root / "app"], cwd=root, capture_output=True, timeout=10)
            found.append((f"standalone embed {mode}", (0, data + b"{}", b""),
                          (result.returncode, result.stdout, result.stderr)))
        end.write_bytes(b"")
        body.write_bytes(b"changed")
        result = subprocess.run([compiler, "run", main], cwd=root, capture_output=True, timeout=60)
        found.append(("rebuild with empty embed", (0, b"changed"), (result.returncode, result.stdout)))
        body.write_bytes(b"\xff")
        main.write_text('fn main() { print(embed("end.txt")) }\n')
        code, output, errors = run(compiler, folder, "format", "src/main.ay")
        found.append(("format with an embed", (0, 'fn main() { print(embed("end.txt")) }\n'),
                      (code, main.read_text())))
        for path, message in [('embed("views/page.txt")', "not valid UTF-8"),
                              ('embed("absent")', "cannot embed"),
                              ('embed("")', "nonempty path"),
                              ('embed("a\\0b")', "zero bytes"),
                              ('embed(name)', "string literal")]:
            main.write_text(f'fn main() {{ _ = {path} }}\n')
            result = subprocess.run([compiler, "check", main], cwd=root, capture_output=True,
                                    text=True, timeout=10)
            found.append((path, (1, True), (result.returncode, message in result.stderr)))
    return found


def storage_results(compiler):
    source = (Path(__file__).resolve().parents[1] / "std/mem.ay").read_text()
    checks = """
fn main() i32 {
    let empty = Storage { None, 0, 0 }
    if larger(0) != 4 or larger(4) != 8 { return 1 }
    empty.items = self::resize(empty.items, larger(empty.capacity), 0)
    if empty.items == None { return 2 }
    release(empty.items)
    let half usize = 1 SHL 63
    let full = Storage { None, half, half }
    if larger(half) != usize::max or larger(usize::max) != usize::max { return 3 }
    let large = Storage { None, half / 4, half / 4 }
    if self::resize(None, larger(large.capacity), 8) != None { return 4 }
    if clone(&full, 2) or full.items != None { return 5 }
    let size usize = 0
    let start = reserve(&size)
    if start == 0 or size < 1 SHL 30 { return 6 }
    if enable(start, 0, PAGE * 3) != STEP { return 7 }
    unsafe {
        let data = ((&start) as raw ^const raw ^u8)^
        let data.<0> = 1
        let data.<PAGE> = 2
        let data.<PAGE * 2> = 3
        pages(start + 1, start + PAGE * 3 - 1)
        if data.<0> != 1 or data.<PAGE> != 0 or data.<PAGE * 2> != 3 { return 8 }
    }
    0
}
"""
    found = []
    with tempfile.TemporaryDirectory() as folder:
        Path(folder, "main.ay").write_text(source.removeprefix("mod std/mem") + checks)
        for mode in ([], ["--release"]):
            result = subprocess.run([compiler, "run", "main.ay", *mode], cwd=folder,
                                    capture_output=True, timeout=60)
            found.append((f"array storage {mode}", (0, b""), (result.returncode, result.stderr)))
    return found


def array_method_results(compiler):
    found = []
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder, "main.ay")
        module = Path(folder, "extras.ay")
        module.write_text("""apply E<> {
    pub fn add(self ^E<>, value own E) { self^.push(value) }
    fn hidden(self E<>) bool { self.len() == 0 }
}
""")
        source.write_text("""use extras
use std/sort
fn main() {
    let a = <3, 1>
    a.add(2)
    a.sort()
    println("{} {}", a.is_sorted(), sort::is_sorted[i32](a))
    let b = <"one">
    b.add("two")
    b.reverse()
    println("{}", b.<0>)
}
""")
        for mode in ([], ["--release"]):
            result = run(compiler, folder, "run", "main.ay", *mode)
            found.append((f"imported array methods {mode}", (0, "true true\ntwo\n", ""), result))
        code, tree, _ = run(compiler, folder, "parse", "extras.ay")
        found.append(("array apply AST", (0, True), (code, "(ArrayApply " in tree)))
        code, _, _ = run(compiler, folder, "format", "extras.ay")
        found.append(("array apply formatting", (0, True), (code, "apply E<>" in module.read_text())))
        for kind, constructor, method in (
            ("Deque", "new", "shift"), ("Deque", "new", "pop"), ("Heap", "min", "pop")
        ):
            source.write_text(
                f"use std/collections {{ {kind} }}\n"
                f"fn main() {{ let q = {kind}[i32]::{constructor}() _ = q.{method}() }}\n"
            )
            for mode in ([], ["--release"]):
                code, _, error = run(compiler, folder, "run", "main.ay", *mode)
                found.append((f"empty {kind}.{method} {mode}", (True, True),
                              (code != 0, "breaks the `require`" in error)))
        for statement in ("a.insert(3, 9)", "_ = a.remove(2)", "a.clear() _ = a.remove(0)"):
            source.write_text(f"fn main() {{ let a = <1, 2> {statement} }}\n")
            for mode in ([], ["--release"]):
                code, _, error = run(compiler, folder, "run", "main.ay", *mode)
                found.append((f"array bounds {statement} {mode}", (True, True),
                              (code != 0, "breaks the `require`" in error)))
        for text, message in (
            ('fn f() { let a = <1> let p = a.min() a.clear() if p != None { println("{}", p^) } }',
             "`a` cannot change here"),
            ("fn f() { let a = <1> let p = a.first() if p != None { p^ = 2 } }", "this pointer only reads"),
            ('fn f() { let a = <"hi"> _ = a.max() }', "`<` does not work on `str`"),
            ('fn f() { let a = <1, 2> _ = a.index("a") }', "expected `i32`, found `str`"),
            ('fn f(a i32<>) { _ = a.contains("x") }', "expected `i32`, found `str`"),
            ("struct X { n i32 } fn f(a X<>) { _ = a.index(X { 1 }) }",
             "`==` does not work on `X`"),
            ('fn f() { let a = <1> a.insert(0, "x") }', "expected `i32`, found `str`"),
            ("fn f() { let a = <1> a.extend(a) }", "`a` cannot change here"),
            ("fn f(a ^const i32<>) { _ = a^.remove(0) }", "this pointer only reads"),
            ("fn f(a i32<>) { _ = a.empty() }", "has no `empty`"),
            ("fn f(a i32<>) { _ = a.any(x |-> x) }", "expected `bool`, found `i32`"),
            ("fn f(a i32<>) { _ = a.all(x |-> x) }", "expected `bool`, found `i32`"),
            ("fn f(a i32<>) { _ = a.fold(0) }", "expected 2 arguments"),
            ("fn f(a i32<>) { _ = a.fold(0, (s, x) |-> x > s) }", "expected `i32`, found `bool`"),
            ("fn f(a i32<>) { _ = a.filter(x |-> x + 1) }", "expected `bool`, found `i32`"),
            ("fn f(a i32<>) { _ = a.map() }", "expected 1 argument, found 0"),
            ("fn f(a i32<>) { _ = a.map(2) }", "expected a function"),
            ("fn f(a i32<>) { _ = a.map((x, y) |-> x) }", "callback must take one array item"),
            ('fn f(a i32<>) { _ = a.map(x |-> println("{}", x)) }', "callback must return a value"),
            ("fn f(a i32<>) { _ = a.map((x str) |-> x.len()) }", "expected `fn(i32) usize`"),
            ("apply T<> { fn wrong[U](self T<>, f fn(T) bool) {} }", "infer one new type"),
            ("apply T<> { fn bad(self T) {} }", "an array method needs"),
            ("apply T<> { fn missing() {} }", "an array method needs"),
            ("apply i32<> { fn f(self i32<>) {} }", "write a type parameter"),
            ("apply T<> { fn push(self T<>) {} }", "reserved for dynamic arrays"),
            ("apply T<> { fn join(self T<>) {} }", "`join` is already declared"),
            ("apply T<> { fn sort(self ^T<>) {} }", "`sort` is already declared"),
            ("apply T<> { fn f(self T<>) {} } apply U<> { fn f(self U<>) {} }",
             "`f` is already declared"),
            ("fn f(a ^const i32<>) { a^.reverse() }", "this pointer only reads"),
            ('fn f() { let a = <1> let p = &a.<0> a.sort() println("{}", p^) }',
             "`a` cannot change here"),
            ('fn f() { let a = <"text"> a.sort() }', "`<` does not work on `str`"),
            ("use std/collections { Set }\nfn f() { let s = Set[i32]::new() for _ in s { s.clear() } }",
             "`s` cannot change here"),
            ("use std/collections { Map }\nfn f(m Map[str, i32]) { for e in m { _ = e.hash } }",
             "`hash` is private"),
            ("use std/collections { Deque }\nfn f(q Deque[i32]) { _ = q.next() }",
             "`next` is private"),
            ("use extras\nfn f(a i32<>) { _ = a.hidden() }", "`hidden` is private"),
        ):
            source.write_text(text + "\nfn main() {}\n")
            code, _, error = run(compiler, folder, "check", "main.ay")
            found.append((text, (1, True), (code, message in error)))
    return found


def ordering_results(compiler):
    found = []
    with tempfile.TemporaryDirectory() as folder:
        source = Path(folder, "main.ay")
        for text, message in (
            ("struct X {} apply X { operator <(a X, b X) i32 { 1 } }",
             "ordering must return `bool`"),
            ("struct X {} apply X { operator <(a X, b i32) bool { true } }",
             "ordering takes two values of the same type"),
            ("use std/collections { Heap }\npub struct X {} fn f() { _ = Heap[X]::min() }",
             "`<` does not work on `X`"),
            ("fn f(items ^const i32<>) { items^.swap(0, 1) }", "this pointer only reads"),
            ("fn f() { let a = <1> a.swap(0) }", "expected 2 arguments"),
            ("fn f() { let a = <1> a.swap(0, true) }", "an index is an integer"),
            ("fn f() { let a = <1, 2> let x = &a.<0> a.swap(0, 1) println(\"{}\", x^) }",
             "`a` cannot change here"),
        ):
            source.write_text(text + "\nfn main() {}\n")
            code, _, error = run(compiler, folder, "check", "main.ay")
            found.append((text, (1, True), (code, message in error)))
        for indices in ("0, 2", "2, 0", "2, 2", "negative, 0"):
            source.write_text("fn main() { let a = <1, 2> let negative i32 = -1 "
                              f"a.swap({indices}) }}\n")
            for mode in ([], ["--release"]):
                code, _, error = run(compiler, folder, "run", "main.ay", *mode)
                found.append((f"swap bounds {indices} {mode}", (101, True),
                              (code, "this index is outside this dynamic array" in error)))
    return found


def heap_results(compiler):
    found = []
    cases = {
        "allocate": "unsafe { let p = alloc u16<n> free p }",
        "resize": "unsafe { let p = alloc u16<1> resize p<n> free p }",
        "array": "let data u16<n> data.push(1)",
    }
    with tempfile.TemporaryDirectory() as folder:
        for name, body in cases.items():
            source = f"fn main() {{ let n usize = 1 SHL 63 {body} }}\n"
            Path(folder, "main.ay").write_text(source)
            for mode in ([], ["--release"]):
                result = subprocess.run([compiler, "run", "main.ay", *mode], cwd=folder,
                                        capture_output=True, timeout=60)
                found.append((f"{name} overflow {mode}", (101, b"error: out of memory\n"),
                              (result.returncode, result.stderr)))
    return found


def precondition_results(compiler):
    cases = [
        ("std/json { Value }", f'json::stringify(Value::number("{number}"))')
        for number in ("", "01", "NaN", "1,null")
    ]
    for call in (
        "pow(-2.0, 0.5)", "pow(0.0, -1.0)", "log(0.0)", "log(-1.0)",
        "asin(1.1)", "acos(-1.1)", "sin(math::exp(1000.0))",
        "cos(math::exp(1000.0))", "tan(math::exp(1000.0))",
    ):
        cases.append(("std/math", f"math::{call}"))

    found = []
    with tempfile.TemporaryDirectory() as folder:
        for module, expression in cases:
            source = f"use {module}\nfn main() {{ _ = {expression} }}\n"
            Path(folder, "main.ay").write_text(source)
            for mode in ([], ["--release"]):
                code, _, error = run(compiler, folder, "run", "main.ay", *mode)
                actual = code, "breaks the `require`" in error
                found.append((f"{expression} {mode}", (101, True), actual))
    return found


def text_overflow_results(compiler):
    found = []
    source = (Path(__file__).resolve().parents[1] / "std/text.ay").read_text()
    helpers = source.removeprefix("mod std/text").split("apply str {", 1)[0]
    cases = {
        "combined text length": 'total(18446744073709551614, <"a", "b">)',
        "string capacity": 'growth(9223372036854775808, 9223372036854775809)',
    }
    with tempfile.TemporaryDirectory() as folder:
        for name, expression in cases.items():
            code = helpers + f"\nfn main() {{ _ = {expression} }}\n"
            Path(folder, "main.ay").write_text(code)
            for mode in ([], ["--release"]):
                result = subprocess.run([compiler, "run", "main.ay", *mode], cwd=folder,
                                        capture_output=True, timeout=60)
                found.append((f"{name} overflow {mode}", 101, result.returncode))
        for expression, message in (
            ("i8::min.abs()", "does not fit in `i8`"),
            ("i64::min.abs()", "does not fit in `i64`"),
            ("(1u8).clamp(4, 2)", "breaks the `require`"),
            ("(1.0).clamp(4.0, 2.0)", "breaks the `require`"),
            ('"".to_int()', "breaks the `require`"),
            ('"-".to_int()', "breaks the `require`"),
            ('"12x".to_int()', "breaks the `require`"),
            ('" 42".to_int()', "breaks the `require`"),
            ('"2147483648".to_int()', "does not fit in `i32`"),
            ('"-2147483649".to_int()', "does not fit in `i32`"),
            ('".".to_float()', "breaks the `require`"),
            ('"1e+".to_float()', "breaks the `require`"),
            ('"1.2.3".to_float()', "breaks the `require`"),
            (r'"1\0.5".to_float()', "breaks the `require`"),
            ('"NaN".to_float()', "breaks the `require`"),
            ('"1e309".to_float()', "this `ensure` is false"),
            ("<0xC0u8, 0x80u8>.to_str()", "not valid UTF-8"),
            ("str::from(<0xC0u8, 0x80u8>)", "not valid UTF-8"),
            ("<1, 2>.slice(0, 3)", "breaks the `require`"),
            ('"é".slice(1, 2)', "breaks the `require`"),
            ('"é".slice(0, 1)', "breaks the `require`"),
            ('"xx".repeat(18446744073709551615usize)', "does not fit in `usize`"),
        ):
            Path(folder, "main.ay").write_text(f"fn main() {{ _ = {expression} }}\n")
            for mode in ([], ["--release"]):
                code, _, error = run(compiler, folder, "run", "main.ay", *mode)
                found.append((f"{expression} {mode}", (101, True), (code, message in error)))
        for expression in (
            '"True".to_bool()',
            '"0".to_bool()',
            '"false!".to_bool()',
            "<1, 2>.slice(2, 1)",
            '"abc".slice(2, 1)',
            '"abc".slice(0, 4)',
        ):
            Path(folder, "main.ay").write_text(f"fn main() {{ _ = {expression} }}\n")
            for mode in ([], ["--release"]):
                code, _, error = run(compiler, folder, "run", "main.ay", *mode)
                found.append((f"{expression} {mode}", (1, True), (code, "breaks the `require`" in error)))
        for expression, message in (
            ("<1, 2>.is_utf8()", "has no `is_utf8`"),
            ("<1, 2>.to_str()", "has no `to_str`"),
            ("'a'.len(1)", "expected 0 arguments"),
            ('<1, 2>.join(",")', "has no `join`"),
            ('"x".slice(1)', "expected 2 arguments"),
            ('"x".contains(1)', "expected `str`, found `i32`"),
        ):
            Path(folder, "main.ay").write_text(f"fn main() {{ _ = {expression} }}\n")
            code, _, error = run(compiler, folder, "check", "main.ay")
            found.append((expression, (1, True), (code, message in error)))
    return found


def certain_results(compiler):
    found = []

    def checked(name, lines, expected):
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "main.ay").write_text(lines)
            _, _, error = run(compiler, folder, "check", "main.ay")
        titles = [line[7:] for line in error.splitlines() if line.startswith("error: ")]
        found.append((f"certain: {name}", expected, titles))

    start = (
        "fn safe(x i32) i32 require { x > 0 } { x }\nfn main() {\n    let items i32<> = <1, 2, 3>\n"
        "    let fixed = [1, 2, 3]\n    let n = 0\n    let big = 2147483647\n"
        "    let far u32 = 32\n    let at usize = 3\n    let total = 7\n"
    )
    zero, bits = "this divides by zero", "`i32` has only 32 bits"
    for line, answer in [
        ("print((5 / n).to_str())", zero),
        ("print((5 % n).to_str())", zero),
        ("total /= n", zero),
        ("print((total SHL far).to_str())", bits),
        ("total SHR= far", bits),
        ("print((5 / n + 1).to_str())", zero),
        ("let none = 0.0 print((5.0 / none).to_str())", zero),
        ("let none = 0.0 print((5.0 / none + 1.0).to_str())", zero),
        ("let none = 0.0 print((5.0 % none * 2.0).to_str())", zero),
        ("let none = 0.0 print(wrap { 5.0 / none + 1.0 }.to_str())", zero),
        ("let none f32 = 0.0 print((5.0 / none + 1.0).to_str())", zero),
        ("print((big + 1).to_str())", "this result does not fit in `i32`"),
        ("print((-(n - big - 1)).to_str())", "this result does not fit in `i32`"),
        ("print((big as u8).to_str())", "`2147483647` does not fit in `u8`"),
        ("print(fixed[at].to_str())", "`3` is outside this array of 3"),
        ("print(items.<items.len()>.to_str())", "no item has the length as its index"),
        ("print(safe(n).to_str())", "this call breaks the `require` at main.ay:1:20"),
    ]:
        checked(line, f"{start}    {line}\n    total = 1\n}}\n", [answer])
    for line in [
        "if n != 0 { print((5 / n).to_str()) }",
        "if n != 0 and 5 / n > 1 { }",
        "if n == 0 or 5 / n > 1 { }",
        "if at < 3 { print(fixed[at].to_str()) }",
        "while n > 0 { print((5 / n).to_str()) }",
        "for i in 0..n { print((i / n).to_str()) }",
        "match n { 0 -> { }, _ -> print((5 / n).to_str()) }",
        "if n == 0 { return } print((5 / n).to_str())",
        "if n > 0 { print(safe(n).to_str()) }",
        "print(wrap { total SHL far }.to_str())",
        "print(wrap { big + 1 }.to_str())",
        "let p = &n p^ = 2 print((5 / n).to_str())",
        "let m = 0 if items.len() == 3 { m = 5 } print((5 / m).to_str())",
        "let huge = 1e308 print(wrap { huge * 10.0 }.to_str())",
        "let huge = 1e308 print(saturate { huge * 10.0 }.to_str())",
        "let m = 0 m += 1 print((5 / m).to_str())",
        "let more = <1> print(items.<more.len()>.to_str())",
    ]:
        checked(line, f"{start}    {line}\n    total = 1\n}}\n", [])

    program = (
        "fn main(args str<>) i32 {\n    let n = args.len() as u32 + 31\n    let x i32 = -3\n"
        '    print("{} ", wrap { x SHL n })\n    print("{} ", wrap { x SHR n })\n'
        '    print("{}", SHIFT)\n    0\n}\n'
    )
    for shift in "x SHL n", "saturate { x SHL n }", "reorder { x SHL n }", "(NOT 0u32) SHR n":
        for mode in [], ["--release"]:
            kind = "u32" if "u32" in shift else "i32"
            with tempfile.TemporaryDirectory() as folder:
                (Path(folder) / "main.ay").write_text(program.replace("SHIFT", shift))
                fine = run(compiler, folder, "run", "main.ay", *mode)
                ended, output, error = run(compiler, folder, "run", "main.ay", *mode, "--", "a")
            last = "1" if kind == "u32" else "-2147483648"
            found.append((f"shift {shift} {mode}", (0, f"-2147483648 -1 {last}"), fine[:2]))
            found.append((
                f"shift too far {shift} {mode}",
                (101, "-3 -3 ", f"error: this shifts `{kind}` by 32 bits or more"),
                (ended, output, error.splitlines()[0]),
            ))
    return found


def given_to_c_results(compiler):
    found = []
    start = (
        "ext struct FILE\next fn abs(n i32) i32\next fn free(p raw ^u8)\n"
        "ext fn puts(text ^const u8) i32\next fn tmpfile() raw ^FILE\n"
        "ext fn fclose(file raw ^FILE) i32\nout fn show(p raw ^u8) { _ = p }\n"
    )
    refused = ["Astry cannot check what C does with a `raw` pointer"]
    for line, answer in [
        ("let x = 5 free((&x) as raw ^u8)", refused),
        ("free(None)", refused),
        ("_ = fclose(tmpfile())", refused),
        ("let f = (p raw ^u8) |-> { free(p) } f(None)", refused),
        ("_ = unsafe { 1 } free(None)", refused),
        ("unsafe { _ = fclose(tmpfile()) }", []),
        ("unsafe { free(None) }", []),
        ("_ = abs(-1)", []),
        ("let text = \"a\".to_c() _ = puts(&text.<0>)", []),
        ("show(None)", []),
        ("let f raw fn(raw ^u8) = free _ = f", []),
    ]:
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "main.ay").write_text(f"{start}fn main() {{ {line} }}\n")
            _, _, error = run(compiler, folder, "check", "main.ay")
        titles = [shown[7:] for shown in error.splitlines() if shown.startswith("error: ")]
        found.append((f"given to C: {line}", answer, titles))
        if answer:
            found.append((f"no way around: {line}", False, "unsafe" in error.split("why")[-1]))
    return found


def titles_of(compiler, source, *words):
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / "main.ay").write_text(source)
        ended, output, error = run(compiler, folder, *(words or ("check",)), "main.ay")
    return ended, output, [line for line in error.splitlines() if re.match("(error|advice): ", line)]


def assembly_results(compiler):
    found = []
    for line, answer in [
        ('asm out {n = "eaxx"} { nop }', "`eaxx` is no register that Astry knows"),
        ("asm in {eax = n} { nop }", 'a register stands in `"`'),
        ('asm in {"rax" = n} { nop }', "`u32` does not fit in `rax`"),
        ("asm { mov rdx, 5 }", "the assembly uses `rdx`, but no list names it"),
        ("asm { cpuid }", "`cpuid` overwrites `rax`, but no list names it"),
        ('asm changes {"rsp"} { nop }', "`rsp` belongs to the stack of the program"),
        ('asm changes {"rax", "eax"} { nop }', "`eax` and `rax` are parts of the same register"),
        ("asm out {FIXED} { nop }", "`FIXED` is a `const`, so it cannot change"),
        ("let m u32 asm out {m} { nop }", "`m` may not have a value yet"),
        ("let x = asm { mov {result}, 1 } _ = x", "nothing here shows the type of the result"),
        ('asm out {n} in {"eax" = n} { nop }', "the lists stand in this order: `in`, `out`, `changes`"),
        ("asm { }", "this `asm` is empty"),
        ("asm { mov eax, {n + 1} }", "`{ }` holds the name of a variable, or `result`"),
        ("asm { again: jmp again }", "a label is a number, because the compiler can copy the assembly"),
        ("asm { 1: jmp 1b }", "`1b` would be read as a binary number, not as this label"),
        ("let f = _good _ = f", "`_good` is assembly, so it can only be called"),
    ]:
        source = f"const FIXED = 1\nasm fn _good() {{ nop }}\nfn main() {{ let n u32 = 1 _ = n unsafe {{ {line} }} }}\n"
        _, _, titles = titles_of(compiler, source)
        found.append((f"assembly: {line}", [f"error: {answer}"], [x for x in titles if x[:5] == "error"]))
    for source, answer in [
        ("fn main() { asm { nop } }", "Astry cannot check what assembly does"),
        ("asm fn _a() { nop }\nfn main() { _a() }", "Astry cannot check what assembly does"),
        ("asm fn a() { nop }\nfn main() { }", "the name of an `asm fn` begins with `_`"),
        ("asm fn _a() u32 { nop }\nfn main() { }", "the assembly sets no result"),
        ("asm fn _a(x u32) { nop }\nfn main() { }", "the assembly does not use `x`"),
        ("struct P { a u32, b u32 }\nasm fn _a() P out {a = \"eax\"} { nop }\nfn main() { }",
         "the assembly does not set `b`"),
    ]:
        found.append((f"assembly: {source}", [f"error: {answer}"], titles_of(compiler, source)[2]))

    start = "fn main() { let n = 1 let p = &n "
    for line, is_refused in [
        ("unsafe { asm out {n} { add {n}, 1 } } println(\"{}\", p^) }", True),
        ("println(\"{}\", p^) unsafe { asm out {n} { add {n}, 1 } } println(\"{n}\") }", False),
    ]:
        titles = titles_of(compiler, start + line)[2]
        found.append((f"assembly: {line}", is_refused, any(x[:5] == "error" for x in titles)))

    for mode in [], ["--release"]:
        for value, kind in ("2", "bool"), ("0xD800", "char"):
            source = f"asm fn _bad() {kind} {{ mov {{result}}, {value} }}\nfn main() {{ println(\"{{}}\", unsafe {{ _bad() }}) }}"
            ended, _, titles = titles_of(compiler, source, "run", *mode)
            answer = f"error: the assembly left no valid `{kind}` as the result"
            found.append((f"assembly leaves a bad {kind} {mode}", (101, [answer]), (ended, titles)))
        with tempfile.TemporaryDirectory() as folder:
            lines = "fn main() {\n    unsafe {\n        asm {\n            nop\n            movv {n}, 1\n"
            source = lines.replace("unsafe", "let n = 1\n    unsafe") + "        }\n    }\n}\n"
            (Path(folder) / "main.ay").write_text(source)
            _, _, error = run(compiler, folder, "build", "main.ay", *mode)
        found.append((f"assembler error {mode}", True, "the assembler refuses this" in error and "main.ay:6:13" in error))
    return found


def muddy_results(compiler):
    found = []
    clean = "fn main() { unsafe { println(\"{}\", 1) } }"
    programs = {
        "Assembly can": "fn main() { unsafe { asm { nop } } }",
        "C can": "ext fn free(p raw ^u8)\nfn main() { unsafe { free(None) } }",
        "A `raw` pointer": "fn main() { let x = 1 let p = (&x) as raw ^i32 unsafe { p^ = 2 } }",
        "Memory managed": "fn main() { unsafe { _ = alloc i32<1> } }",
        "`trusted` gives": "fn main() { let x = 1 println(\"{}\", unsafe { trusted { x + 1 } }) }",
    }
    for start, source in programs.items():
        with tempfile.TemporaryDirectory() as folder:
            (Path(folder) / "main.ay").write_text(source)
            ended, _, error = run(compiler, folder, "check", "main.ay")
            (Path(folder) / "astry.toml").write_text('name = "app"\nmain = "main.ay"\n[advice]\nmuddy = false\n')
            _, _, silent = run(compiler, folder, "check", "main.ay")
        has_all = "advice: this program is muddy, Astry cannot check 1 place in it" in error
        has_all = has_all and f"  unsafe now\n    {start}" in error and "`muddy = false`" in error
        found.append((f"muddy: {start}", (0, True), (ended, has_all)))
        found.append((f"muddy turned off: {start}", False, "muddy" in silent))
    found.append(("not muddy", [], titles_of(compiler, clean)[2]))
    return found


def main():
    compiler = str(Path(sys.argv[1]).resolve())
    results = results_of(compiler) + memory_results(compiler) + feedback_results(compiler)
    results += project_results(compiler) + library_results(compiler) + fix_results(compiler)
    results += generic_results(compiler) + ordering_results(compiler)
    results += array_method_results(compiler)
    results += apply_results(compiler) + callback_results(compiler) + io_results(compiler)
    results += fs_results(compiler) + process_results(compiler) + argument_results(compiler)
    results += precondition_results(compiler)
    results += text_overflow_results(compiler) + heap_results(compiler) + storage_results(compiler)
    results += embed_results(compiler) + tracker_results(compiler)
    results += certain_results(compiler)
    results += given_to_c_results(compiler)
    results += assembly_results(compiler) + muddy_results(compiler)
    wrong = [result for result in results if result[1] != result[2]]
    for name, wanted, found in wrong:
        print(f"--- {name}\nwanted: {wanted}\nfound:  {found}")
    print(f"{len(results) - len(wrong)} right, {len(wrong)} wrong")
    sys.exit(bool(wrong))


main()
