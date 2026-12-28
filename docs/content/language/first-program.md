+++
title = "First program"
description = "Writing, checking, and running a small program."
weight = 1
+++

This page needs an installed compiler, see [Install](@/compiler/install.md).

## Hello

An Astry program starts at the function `main`. Save this file as `main.ay`:

```astry
fn main() {
    print("Hello, world!\n")
}
```

```terminal
$ astry run main.ay
Hello, world!
```

`print` does not add a line break, so the text ends in `\n`.

## A larger example

This program counts the words that are longer than a limit:

```astry
fn count_long(words str<>, limit usize) i32 {
    let count = 0
    for word in words {
        if word.len() > limit { count += 1 }
    }
    count
}

fn main() {
    let words = <"stone", "of", "dragon">
    let long = count_long(words, 3)
    print("{long} of {} words are long\n", words.len())
}
```

```terminal
$ astry run main.ay
2 of 3 words are long
```

- `words str<>` is a parameter with the name `words` and the type `str<>`, a growable list of texts. The type always follows the name.
- `let` declares a variable. The compiler finds its type from the value.
- The last expression of a function is its result, so `count` needs no `return`.
- `{long}` in the text shows the variable `long`. `{}` shows the next value after the text.
- Statements need no `;` at the end of a line.

## Comments

`//` starts a comment that ends with the line.

## main

`main` has one of these forms:

| Form | Use |
| --- | --- |
| `fn main()` | The program ends with exit code 0 |
| `fn main() i32` | The result is the exit code |
| `fn main(args str<>) i32` | `args` holds the words after the program's name |

`astry run main.ay -- one two` passes `one` and `two` to the program.

## Statements and lines

A line break has no meaning of its own. Four symbols can both continue a line and start a new statement: `-`, `(`, `[`, and `<`. A line that starts with one of them after a complete expression is an error:

```astry
let n = 5
let total = n
-1
```

```terminal
$ astry check main.ay
error: unclear if this continues the line above: if it does, move `-` to the end of that line, if not, end that line with `;`
  main.ay:4:1
  4 | -1
    | ^

1 error
```

A symbol at the end of the line continues the calculation. A `;` ends the statement.

A calculated value that nothing uses is also an error. `_ =` discards a value on purpose:

```astry
let n = 5
_ = n - 1
```
