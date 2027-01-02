+++
title = "Types"
description = "Numbers, booleans, characters, and conversions."
weight = 3
+++

## Basic types

| Type | Description |
| --- | --- |
| `i8` `i16` `i32` `i64` `isize` | Signed integers |
| `u8` `u16` `u32` `u64` `usize` | Unsigned integers |
| `f32` `f64` | Floating-point numbers |
| `bool` | `true` or `false` |
| `char` | One Unicode character |
| `str` | Finished text, see [Text](@/language/text.md) |
| `String` | Text that is being built, see [Text](@/language/text.md) |

`isize` and `usize` have the size of a pointer. Lengths and indexes are `usize`. Astry supports 64-bit systems.

Integers, booleans, characters and both text types have a `hash()` method that returns `u64`. It needs no import. See [hashing and equality](@/language/collections.md#hashing-and-equality).

These types combine into others:

| Form | Description | Page |
| --- | --- | --- |
| `T[n]` | Fixed array of `n` items | [Arrays](@/language/arrays.md) |
| `T<>` | Dynamic array, which can grow | [Arrays](@/language/arrays.md) |
| `^T` `^const T` | Pointer | [Pointers](@/language/pointers.md) |
| `raw ^T` | Pointer for memory managed by hand | [Manual memory](@/language/manual-memory.md) |

## Second names

`type` gives a type a second name. Both names stand for the same type, so their values need no conversion:

```astry
struct Point {
    x i32,
    y i32
}

type Place = Point
type Path = Place<>

fn length(path Path) usize {
    path.len()
}

fn main() {
    let start = Place { 1, 2 }
    println("{}", length(<start, Point { x = 3, y = 4 }>))
}
```

```terminal
$ astry run main.ay
2
```

- A second name can be used in every place where the first one can, except after `apply`.
- `pub type` makes the name visible in other modules.
- Error messages show the first name.

## Number literals

| Literal | Examples |
| --- | --- |
| Integer | `255` `1_000` |
| Hexadecimal | `0xFF` |
| Octal | `0o755` |
| Binary | `0b1010_0101` |
| Float | `2.5` `1e5` `2.5e-3` |

A literal takes the type that its place needs. Without such a place, an integer is `i32` and a float is `f64`. A literal that does not fit its type is an error:

```astry
let small u8 = 255
let large u8 = 256      // error: `256` does not fit in `u8`
```

A type directly after a number gives the literal that type. `5u8` means the same as `5 as u8`:

```astry
let level = 200u8
let mask = 0b1111_0000u8
let half = 0.5f32
```

- Every integer type and float type can be a suffix.
- A float literal takes only `f32` or `f64`. An integer literal takes both kinds, so `3f32` is `3.0`. In a hexadecimal number, `f32` is read as digits.
- A `_` stands between two digits, not before the suffix.
- Zeros at the start of a decimal number change nothing: `017` is `17`. Only `0o` makes a number octal.
- A number in a pattern has the type of the matched value and takes no suffix.

`u8::max` and `u8::min` give the limits of an integer type.

## Number methods

These methods need no import. Arguments and results have the same type as the receiver.

| Call | Available on | Result |
| --- | --- | --- |
| `x.abs()` | Signed integers and floats | Absolute value |
| `x.min(y)` | All integers and floats | Smaller value |
| `x.max(y)` | All integers and floats | Larger value |
| `x.clamp(low, high)` | All integers and floats | The nearest value in the inclusive range |

```astry
fn main() {
    let offset = -12
    let width usize = 80
    let opacity = 1.25
    println("{} {} {}", offset.abs(), width.max(40).min(72), opacity.clamp(0.0, 1.0))
}
```

```terminal
$ astry run main.ay
12 72 1.0
```

The absolute value of a signed integer's minimum cannot fit in the same type. Calling `i32::min.abs()`, for example, stops the program. A clamp also stops if the bounds are reversed or either bound is NaN.

For floats, `abs()` turns negative zero into positive zero. As in [std/math](@/language/math.md), `min` and `max` return the second value when the two compare equal or either is NaN. Clamping a NaN value with valid bounds returns NaN.

## Float classification

These methods work on `f32` and `f64` without an import. Each returns a `bool`. Exactly one is true for any given value.

| Call | Returns true for |
| --- | --- |
| `x.is_nan()` | Any NaN (not a number) |
| `x.is_finite()` | All finite values, including both signed zeros and subnormal numbers |
| `x.is_infinite()` | Positive or negative infinity |

```astry
fn main() {
    let reading = 0.25f32
    println("{} {} {}", reading.is_nan(), reading.is_finite(), reading.is_infinite())
}
```

```terminal
$ astry run main.ay
false true false
```

## Conversions

The compiler never changes the type of a number by itself. `as` converts a value. To [parse text](@/language/text.md#parsing-values), use `to_int()`, `to_float()` or `to_bool()`.

```astry
let count i32 = 7
let wide = count as i64
let ratio = count as f64 / 2.0
let letter = 65 as char
let digit = '7' as i32 - '0' as i32
```

`as` keeps the value or stops the program. It never changes the value silently.

| Conversion | Result |
| --- | --- |
| `n as u8` | Stops when `n` does not fit |
| `2.5 as i32` | An error, because `2.5` is not a whole number |
| `x.trunc() as i32` | `x` without its decimals. `floor()`, `ceil()`, and `round()` also give a whole number |
| `x as f32` | Stops when `f32` cannot hold the `f64` value exactly |
| `x.to_f32()` | The nearest `f32` |
| `wrap { n as u8 }` | Keeps only the low 8 bits |
| `saturate { n as u8 }` | The nearest value of `u8`, also when `n` is a float |

`as` binds tighter than arithmetic: `a + b as i64` converts only `b`.
