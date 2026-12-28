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

Both sides must have the same type. Division and remainder by zero stop the program.

## Overflow

A result that does not fit its type stops a debug program. In a release program it wraps around. A block chooses the behavior for the arithmetic written inside it:

| Block | Result that does not fit |
| --- | --- |
| none | Stops in debug, wraps around in release |
| `checked { }` | Stops in debug and in release |
| `wrap { }` | Wraps around |
| `saturate { }` | Becomes the smallest or largest value of the type |
| `unchecked { }` | Stops in debug, undefined in release |

```astry
fn main() {
    let a u8 = 250
    let b u8 = 10
    let wrapped = wrap { a + b }
    let limited = saturate { a + b }
    print("{wrapped} {limited}\n")
}
```

```terminal
$ astry run main.ay
4 255
```

A block does not change the functions that it calls. `unchecked` is a promise by the programmer that the result fits.

## Comparison

`==` `!=` `<` `<=` `>` `>=` compare two values of the same type. `==` and `!=` also compare text. They do not work on structs, enums, arrays, and vectors.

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
- The shift count is an unsigned integer. A count that is known to be too large is an error, any other count is reduced to the width of the type.
- `SHR` keeps the sign of a signed integer.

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
