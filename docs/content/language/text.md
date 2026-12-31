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

`print`, `println`, `eprint`, `eprintln`, and `push` replace braces in their text:

| Form | Shows |
| --- | --- |
| `{name}` | The variable `name` |
| `{}` | The next value after the text |
| `{{` `}}` | `{` and `}` |

Numbers, `bool`, `char`, `str`, and `String` can be shown. Between the braces stands only a name, so other values follow the text: `println("{}", a + b)`.
