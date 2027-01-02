+++
title = "Control flow"
description = "Conditions, loops, match, and blocks as values."
weight = 5
+++

## if

```astry
fn sign(n i32) i32 {
    if n < 0 {
        -1
    } else if n == 0 {
        0
    } else {
        1
    }
}
```

The condition is a `bool` and needs no parentheses. The braces are required. An `if` with an `else` has a value, so it can stand where a value is expected:

```astry
let n = 5
let size = if n > 3 { "large" } else { "small" }
```

## Loops

| Loop | Runs |
| --- | --- |
| `loop { }` | Until `break` or `return` |
| `while condition { }` | As long as the condition is true |
| `for i in 0..10 { }` | For 0 to 9 |
| `for i in 0..=10 { }` | For 0 to 10 |
| `for item in items { }` | For each item of an array or [collection](@/language/collections.md#iteration) |

`break` leaves a loop, and `continue` starts its next round. A label names an outer loop:

```astry
fn main() {
    loop 'search {
        for i in 1..10 {
            if i * i > 20 {
                println("{i}")
                break 'search
            }
        }
    }
}
```

```terminal
$ astry run main.ay
5
```

The variable of a `for` cannot change. A `for` borrows its array or collection until the loop ends. Changing it inside the loop gives an error.

```astry
let numbers = <1, 2, 3>
for n in numbers {
    numbers.push(n)     // error: `numbers` cannot change here, the loop still uses it
}
```

## match

`match` compares a value with patterns and takes the first arm that fits.

```astry
fn name(n i32) str {
    match n {
        0 -> "zero",
        1 | 2 -> "small",
        _ -> "large"
    }
}
```

- A pattern is an integer, a character, a text, `true`, `false`, a variant of an enum, or `_` for everything else.
- `|` joins several patterns.
- Arms are separated by commas.
- `return`, `break`, and `continue` need a block: `0 -> { return 1 },`.
- The arms must cover every possible value. The compiler reports a missing one.

[Structs and enums](@/language/structs-and-enums.md) shows patterns that take the values out of a variant.

## Blocks

A block in braces has a value when it ends in an expression:

```astry
let area = {
    let width = 4
    let height = 3
    width * height
}
```
