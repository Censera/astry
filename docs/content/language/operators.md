+++
title = "Operators"
description = "Arithmetic, overflow, logic, and bits."
weight = 6
+++

## Arithmetic

| Operator | Meaning |
| --- | --- |
| `+` `-` `*` `/` | Add, subtract, multiply, divide |
| `%` | Remainder, with the sign of the left side |
| `+=` `-=` `*=` `/=` `%=` | Calculate and assign |

Both sides must have the same type. [Structs and enums](#operators-for-a-type) can have operators of their own. Division and remainder by zero stop the program.

## Overflow

An integer result that does not fit its type stops the program, in debug and in release. A block chooses the behavior for the arithmetic and the [conversions](@/language/types.md#conversions) to integers written inside it:

| Block | Result that does not fit |
| --- | --- |
| none | Stops |
| `checked { }` | Stops, also inside another block. In release, it also stops for a float result that is infinite or not a number |
| `wrap { }` | Wraps around |
| `saturate { }` | Becomes the smallest or largest value of the type |
| `trusted { }`, only inside `unsafe` | Stops in debug, undefined in release. Conversions stop in both |

```astry
fn main() {
    let a u8 = 250
    let b u8 = 10
    let wrapped = wrap { a + b }
    let limited = saturate { a + b }
    println("{wrapped} {limited}")
}
```

```terminal
$ astry run main.ay
4 255
```

A block does not change the functions that it calls.

`unsafe { trusted { a + b } }` leaves out the check for faster code. It is only correct when the result always fits.

## Order of float math

A float result is rounded, so `(a + b) + c` and `a + (b + c)` can differ in the last digits. The compiler keeps the written order, which prevents it from adding several numbers at once. `reorder { }` allows another order:

```astry
fn total(values ^const f64<>) f64 {
    let sum = 0.0
    reorder {
        for i in 0..values^.len() { sum += values^.<i> }
    }
    sum
}

fn main() {
    let values = <1.5, 2.5, 3.0>
    println("{}", total(&values))
}
```

```terminal
$ astry run main.ay
7.0
```

- Only `f32` and `f64` math written inside the block changes. Functions that it calls do not.
- The last digits of a release program can differ from those of a debug program, which keeps the written order.
- Integers inside the block keep their overflow check.
- Inside `checked { }`, float math keeps its order.
- `reorder` is not a reserved word. It has this meaning only directly before `{`.

## Comparison

`==` `!=` `<` `<=` `>` `>=` compare two values of the same type. `==` and `!=` also compare text. Structs and enums can define [equality and ordering](#operators-for-a-type). Arrays have no equality operator.

Comparisons do not chain. Write `a < b and b < c`.

## Logic

| Word | Symbol | Meaning |
| --- | --- | --- |
| `and` | `&&` | Both are true |
| `or` | `\|\|` | At least one is true |
| `xor` | `~~` | Exactly one is true |
| `not` | `!` | The opposite |

The word and the symbol mean the same. `and` and `or` do not calculate the right side when the left side already decides the result.

## Bits

| Operator | Meaning |
| --- | --- |
| `AND` `OR` `XOR` `NOT` | Combine the bits of integers |
| `SHL` `SHR` | Shift left and right |

```astry
let color u32 = 0xFF8040
let green = color SHR 8 AND 255
let marked = color OR 1
```

- Each of these also has an assigning form, such as `AND=` and `SHL=`.
- The shift count is an unsigned integer and smaller than the number of bits in the type. A larger count stops the program, in debug and in release. In `wrap { }`, the count is reduced to the width of the type: a shift of an `i32` by 33 shifts by 1.
- `SHR` keeps the sign of a signed integer.

## Operators for a type

`operator` in an `apply` block gives a struct or an enum an operator.

```astry
struct Vec2 { x f32, y f32 }

apply Vec2 {
    operator +(a Vec2, b Vec2) Vec2 { Vec2 { a.x + b.x, a.y + b.y } }
    operator *(a Vec2, n f32) Vec2 { Vec2 { a.x * n, a.y * n } }
    operator *(n f32, a Vec2) Vec2 { a * n }
    operator -(a Vec2) Vec2 { Vec2 { -a.x, -a.y } }
}

fn main() {
    let place = Vec2 { 1.0, 2.0 }
    let speed = Vec2 { 4.0, 0.0 }
    place += speed * 0.5
    println("{} {}", place.x, place.y)
}
```

```terminal
$ astry run main.ay
3.0 2.0
```

- `+`, `-`, `*`, `/`, and `%` between two values can be written, and `-` before one value.
- `operator ==` takes two values of the same type and must return `bool`. Astry uses its negation for `!=`. See [custom collection keys](@/language/collections.md#hashing-and-equality).
- `operator <` takes two values of the same type and returns `bool`. For `a > b`, Astry evaluates `a` first, then `b`, and calls `<` with the values in reverse order. This also supports [heaps](@/language/collections.md). It does not define `<=` or `>=`.
- One operator can exist several times for different types. At least one of the values must have the type of the `apply` block.
- `a += b` uses `operator +` and stores the result in `a`. The other assigning forms work in the same way.
- Arithmetic operators keep the written operand order. `2.0 * v` needs an operator with the number first.
- An operator reads its values and gives a new one. Its parameters cannot be pointers and cannot take `own`.
- The order of operators stays the same.

## Order of operators

The first row binds tightest.

| Operators |
| --- |
| `.` `::` `f()` `[i]` `.<i>` `^` `as` after a value |
| `-` `!` `not` `NOT` `&` before a value |
| `*` `/` `%` |
| `+` `-` |
| `SHL` `SHR` |
| `AND` |
| `XOR` |
| `OR` |
| `..` (joins text) |
| `==` `!=` `<` `>` `<=` `>=` |
| `and` |
| `xor` |
| `or` |
| `=` and the assigning forms |

Expressions are calculated from left to right.
