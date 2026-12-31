+++
title = "Text"
description = "str, String, and showing values."
weight = 7
+++

Astry has two types for text. `str` is finished and never changes. `String` can grow. Both hold UTF-8.

## str

```astry
fn main() {
    let name = "Astry"
    let line = "Hello, " .. name
    println("{line}: {} bytes", line.len())
}
```

```terminal
$ astry run main.ay
Hello, Astry: 12 bytes
```

| Form | Result |
| --- | --- |
| `a .. b` | A new text, `a` followed by `b` |
| `a == b` | Whether the texts are equal |
| `s.len()` | The length in bytes |
| `s.<i>` | The byte at position `i`, as `u8` |
| `s.bytes()` | A copy of the bytes, as `u8<>` |
| `s.chars()` | The characters, as `char<>` |
| `s.to_c()` | A copy for [C functions](@/language/c-functions.md#text), with a zero byte at its end |
| `str::from(bytes)` | A text from bytes. Stops when they are not valid UTF-8 |
| `str::from_c(p)` | A copy of a text from a [C function](@/language/c-functions.md#text) |
| `s.copy()` | A second text |
| `x.to_str()` | The text of a number, `bool`, or `char` |

To check bytes before calling `str::from`, add `use std/utf8` and call `utf8::is_utf8(bytes)`. It returns `false` for invalid or incomplete sequences. The usual text operations need no import.

A character takes 1 to 4 bytes, so `s.<i>` and `s.len()` count bytes, not characters. `s.chars()` gives whole characters:

```astry
fn main() {
    let word = "né!"
    println("{} bytes, {} characters", word.len(), word.chars().len())
    println("{} {}", word.<1>, word.chars().<1>)
    for c in word.chars() { print("[{c}]") }
    println("")
}
```

```terminal
$ astry run main.ay
4 bytes, 3 characters
195 é
[n][é][!]
```

`s.chars()` reads the whole text and makes a new array. To read many positions, keep the array in a variable.

`..` joins only text. Other values need `to_str()`.

The characters `\n` `\r` `\t` `\0` `\\` `\"` and `\'` stand for special characters. A text literal stays on one line.

## String

`String` builds a text step by step. `all = all .. word` in a loop copies the whole text in every round, and `push` does not.

```astry
fn list(words str<>) str {
    let out = String::new()
    for word in words {
        out.push("- {word}\n")
    }
    out.to_str()
}

fn main() {
    print(list(<"one", "two">))
}
```

```terminal
$ astry run main.ay
- one
- two
```

| Form | Description |
| --- | --- |
| `String::new()` | An empty text |
| `out.push(text)` | Adds text at the end |
| `out.pop()` | Takes the last character. Stops when the text is empty |
| `out.clear()` | Removes everything and keeps the memory |
| `out.to_str()` | A finished `str`, as a copy |

Reading works as for `str`. A `String` can be passed where a function borrows a `str`.

## Showing values

`print`, `println`, `eprint`, `eprintln`, `format`, and `push` replace braces in their text:

| Form | Shows |
| --- | --- |
| `{name}` | The variable `name` |
| `{}` | The next value after the text |
| `{0}` | The first value after the text, `{1}` the second. It must be a name, a field, or a literal, because it can be shown several times |
| `{{` `}}` | `{` and `}` |

Numbers, `bool`, `char`, `str`, and `String` can be shown. An expression follows the text: `println("{}", a + b)`.

A float shows the shortest digits that lead back to the same value. From `1e16`, and below `0.0001`, it is shown with an exponent.

### Creating a text

`format` returns the finished text instead of writing it. The operator `..` joins two texts, `format` also accepts numbers and other values.

```astry
fn score(name str, points i32) str {
    format("{name:<5}{points:>4}")
}

fn main() {
    let line = score("Ada", 12)
    println("[{line}]")
}
```

```terminal
$ astry run main.ay
[Ada    12]
```

### Width, precision, and bases

After a `:` stands how the value is shown. The syntax is the one of Rust: `{value:[fill][alignment][sign][#][0][width][.precision][type]}`. Every part can be left out.

```astry
fn main() {
    let price = 120.0
    let name = "Ada"
    println("[{price:.2}] [{name:>6}] [{name:*^7}]")
    println("[{:04}] [{:+}] [{:x}] [{:#b}]", 7, 7, 255, 5)
    let width usize = 8
    println("[{price:width$.1}] [{price:e}]")
}
```

```terminal
$ astry run main.ay
[120.00] [   Ada] [**Ada**]
[0007] [+7] [ff] [0b101]
[   120.0] [1.2e2]
```

| Part | Meaning |
| --- | --- |
| fill | The character that fills the width, a space if it is left out. It needs an alignment |
| `<` `^` `>` | Left, center, right. Without it, numbers are on the right and other values on the left |
| `+` | Also shows the sign of a positive number |
| `#` | Shows the prefix `0x`, `0o`, or `0b` |
| `0` | Fills the width with zeros between the sign and the number |
| width | The least number of characters. A longer value is not cut |
| `.precision` | For a float, the digits after the point. For a `str` or a `String`, the most characters that are shown |
| `x` `X` `o` `b` | A whole number in base 16, 8, or 2. A negative number shows its bits: `-1 as i8` is `ff` |
| `e` `E` | A number with an exponent |

- A precision rounds the exact value of the float. A value exactly in the middle goes to the even digit: `{:.0}` shows `2.5` as `2`.
- `width$` and `.digits$` take the width and the precision from a variable of type `usize`. `1$` takes them from the values after the text.
- A width or precision can be at most 65535. A larger one is an error, or stops the program if it comes from a variable.
- A part that has no effect on the type of the value is an error, such as `{:x}` for a float.
- The types `?` and `p` and the precision `.*` of Rust do not exist.
