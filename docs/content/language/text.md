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
| `c.len()` | The UTF-8 byte length of a `char`, from 1 to 4 |
| `bytes.is_utf8()` | Whether a `u8<>` array contains valid UTF-8 |
| `bytes.to_str()` | A new `str` made from a copy of the bytes |
| `str::from(bytes)` | A new `str` that takes ownership of the byte array |
| `str::from_c(p)` | A copy of a text from a [C function](@/language/c-functions.md#text) |
| `s.copy()` | A second text |
| `x.to_str()` | The text of a number, `bool`, or `char` |

## UTF-8 and byte arrays

These operations need no import. Use `bytes.is_utf8()` to check untrusted input. It returns `false` for invalid or incomplete sequences. An empty array is valid UTF-8.

Use `bytes.to_str()` when you need to keep the bytes. Use `str::from(bytes)` to transfer ownership and avoid copying. Both conversions stop the program if the bytes are invalid.

```astry
fn main() {
    let bytes = "café".bytes()
    if bytes.is_utf8() {
        let original = bytes.to_str()
        bytes.<0> = 'C' as u8
        let changed = str::from(bytes)
        println("{} {}", original, changed)
    }
    println("{} bytes", 'é'.len())
}
```

```terminal
$ astry run main.ay
café Café
2 bytes
```

A character takes 1 to 4 bytes, so `s.<i>` and `s.len()` count bytes, not characters. `s.chars()` gives whole characters:

```astry
fn main() {
    let word = "né!"
    println("{} bytes, {} characters", word.len(), word.chars().len())
    println("{} {}", word.<1>, word.chars().<1>)
    for c in word.chars() {
        print("[{c}]")
    }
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

## Character methods

These methods work directly on a `char` without an import. Case conversion returns one `char` and follows the same [case conversion rules](#case-conversion) as text.

| Call | Result |
| --- | --- |
| `c.upper()` | Uppercase character, or the original character if unchanged |
| `c.lower()` | Lowercase character, or the original character if unchanged |
| `c.is_upper()` | Whether the character has the Unicode Uppercase property |
| `c.is_lower()` | Whether the character has the Unicode Lowercase property |
| `c.is_ascii()` | Whether the code point is in U+0000 through U+007F, including control characters |
| `c.is_digit()` | Whether the character is a Unicode decimal digit |
| `c.is_letter()` | Whether the character belongs to a Unicode letter category |
| `c.is_space()` | Whether the character is whitespace as recognized by `trim()` |

```astry
fn main() {
    for c in "a ٣猫!".chars() {
        if c.is_space() {
            continue
        }

        if c.is_letter() {
            println("Letter {}", c.upper())
        } else if c.is_digit() {
            println("Digit {}", c)
        }
    }

    println("Lowercase {}", 'Z'.lower())
    println("{} {} {}", 'É'.is_upper(), 'ß'.is_lower(), '猫'.is_ascii())
}
```

```terminal
$ astry run main.ay
Letter A
Digit ٣
Letter 猫
Lowercase z
true true false
```

Classification follows Unicode 16.0. For example, `'٣'` and `'８'` are decimal digits. Superscripts such as `'²'` are not. Letters include uncased characters such as `'猫'`. Spaces include tabs, line breaks and nonbreaking spaces.

Case checks are independent of `is_letter()`. For example, `'猫'` is a letter with neither case, while `'Ⅳ'` is an uppercase Roman numeral. Titlecase characters such as `'ǅ'` return `false` for both case checks.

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

## Converting values to text

Every integer, float, `bool` and `char` has a built-in `.to_str()` method. It returns a `str` with the same spelling as printed output. Integers use decimal digits, floats keep the precision of their type, and booleans use lowercase `true` or `false`. A character becomes its UTF-8 text.

```astry
fn main() {
    let count = 42
    let rate = 0.5
    let label = '★'.to_str() .. " " .. count.to_str()
    println(label .. " at " .. rate.to_str() .. " active=" .. true.to_str())
}
```

```terminal
$ astry run main.ay
★ 42 at 0.5 active=true
```

## Parsing values

Both `str` and `String` support these conversions without an import. They borrow the text and leave it unchanged.

| Call | Result | Accepted input |
| --- | --- | --- |
| `s.to_int()` | `i32` | Decimal digits with an optional leading `+` or `-` |
| `s.to_float()` | `f64` | A signed or unsigned decimal number with an optional fraction and exponent |
| `s.to_bool()` | `bool` | Exactly `"true"` or `"false"` |

```astry
fn main() {
    let count = " 42 ".trim().to_int()
    let rate = String::new()
    rate.push("1.25e2")
    let enabled = "true".to_bool()
    if enabled {
        println("Count {} Rate {}", count, rate.to_float())
    }
}
```

```terminal
$ astry run main.ay
Count 42 Rate 125.0
```

The entire input must match. Call `trim()` first to accept surrounding whitespace. Numbers use ASCII digits without separators, base prefixes or type suffixes. Floats accept `"12"`, `"12."`, `".5"` and `"-2.5E-3"`. An exponent needs at least one digit. The decimal point is always `.`, regardless of the system locale.

Invalid input and overflow stop the program in both debug and release builds. For example, `"12px".to_int()`, `"NaN".to_float()` and `"True".to_bool()` all stop. Very small floats can round to zero.

## Text methods

These methods work on both `str` and `String` without an import. They borrow their inputs and leave them unchanged. Methods that return text produce an owned `str`, even when called on a `String`. See [Parsing values](#parsing-values) to convert text to a number or boolean.

| Call | Result |
| --- | --- |
| `s.contains(part)` | Whether `part` occurs anywhere in the text |
| `s.start_with(prefix)` | Whether the text begins with `prefix` |
| `s.end_with(suffix)` | Whether the text ends with `suffix` |
| `s.index(part)` | First matching byte offset as `usize`, or `s.len()` if missing |
| `s.slice(start, end)` | Bytes from `start` up to but excluding `end`, as text |
| `s.split(separator)` | A dynamic array of fields of type `str<>` |
| `s.lines()` | A `str<>` of lines without their LF or CRLF endings |
| `s.trim()` | Text with surrounding Unicode whitespace removed |
| `s.replace(old, new)` | Text with all nonoverlapping matches replaced from left to right |
| `s.upper()` | Uppercase text |
| `s.lower()` | Lowercase text |
| `s.repeat(count)` | Text repeated `count` times, with `count` of type `usize` |
| `parts.join(separator)` | One `str` with the separator between items of a `str<>` array |

```astry
fn main() {
    let line = String::new()
    line.push("  Hello Astry  ")
    let slug = line.trim().split(" ").join("-").lower()
    println("{}", slug)
    println("{}", slug.replace("-", " ").upper())
    println("{}", "=".repeat(5))
}
```

```terminal
$ astry run main.ay
hello-astry
HELLO ASTRY
=====
```

### Searching and slicing

Searches are case-sensitive. The empty string matches at offset zero, including in empty text. Every text begins and ends with the empty string. Use `contains` for membership and `index` for a position.

Both slice endpoints are byte offsets of type `usize`. The program stops if `start > end`, if either offset exceeds the byte length, or if either cuts through a UTF-8 character. Equal endpoints at a character boundary give an empty string.

```astry
fn main() {
    let path = "café/menu"
    let slash = path.index("/")
    if slash < path.len() {
        println("{} bytes before slash", slash)
        println("{}", path.slice(0, slash))
    }
    println("{} {}", path.start_with("ca"), path.end_with("menu"))
}
```

```terminal
$ astry run main.ay
5 bytes before slash
café
true true
```

### Empty inputs and separators

- `split` preserves empty fields, including at the ends. For example, `"a,,b,".split(",").join("|")` gives `"a||b|"`.
- `lines()` keeps blank lines and treats a lone `\r` as text. Empty input gives an empty array. A final newline adds no extra field, so `"one\r\n\ntwo\n".lines().join("|")` gives `"one||two"`.
- `split("")` returns one string per Unicode scalar value. On empty text it returns an empty array. Splitting empty text with a nonempty separator returns one empty field.
- `join` returns an empty string for an empty array. An empty separator concatenates the items directly.
- `replace("", "-")` inserts a dash at every character boundary, including the start and end. For example, `"é!".replace("", "-")` gives `"-é-!-"`.
- `repeat(0)` returns an empty string.

### Case conversion

`upper` and `lower` use simple, one-character case mappings. They preserve punctuation and do not expand one character into several. Non-ASCII conversions use the system's `C.UTF-8` locale without changing the process locale. If that locale is unavailable, only ASCII letters change.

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
