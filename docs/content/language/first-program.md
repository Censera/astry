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
    println("Hello, world!")
}
```

```terminal
$ astry run main.ay
Hello, world!
```

`println` prints a text and ends the line. `print` does not end the line.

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
    println("{long} of {} words are long", words.len())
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

`//` starts a comment that ends with the line. `/*` starts a comment that ends with `*/`, on the same line or on a later one.

```astry
fn area(width i32, height i32) i32 { width * height }

fn main() {
    // the size of the window
    println("{}", area(/* width */ 4, /* height */ 3))

    /* println("old") /* a comment inside a comment */
    println("older") */
}
```

```terminal
$ astry run main.ay
12
```

Comments with `/*` can contain other comments, and each `/*` needs its own `*/`. This way, code that already has comments can be put in a comment. A comment counts as a space. Inside a text, `//` and `/*` are part of the text.

## main

`main` has one of these forms:

| Form | Use |
| --- | --- |
| `fn main()` | The program ends with exit code 0 |
| `fn main() i32` | The result is the exit code |
| `fn main(args str<>) i32` | `args` holds the words after the program's name |

`astry run main.ay -- one two` passes `one` and `two` to the program. You can also read these arguments and the invocation name with [`std/env`](@/language/env.md#command-line-arguments).

## Statements and lines

A line break does not end a statement. Usually the compiler sees where a statement ends. Four symbols can both continue the line above and start a new statement: `<`, `(`, `[`, and `-`. The compiler decides when only one reading can work:

| The line starts with | It starts a new statement when | It continues the line above when |
| --- | --- | --- |
| `<` | it is a list, such as `<1, 2>` | it is a comparison, such as `< limit` |
| `(` or `[` | it is the value of the block, or does something on its own, such as `(a + b).show()` | it would do nothing on its own |
| `-` | it is the value of the block | the block does not need a value there |

A value such as `(3)` or `-1` in the middle of a block has no effect, so it belongs to the line above.

After an `if` without `else`, a `for`, or a `while`, all four start a new statement. After `return`, all four continue the value.

In this function, `-1` is the result, because a function with a result needs a value at its end:

```astry
fn before(n i32) i32 {
    let last = n
    println("before {last}")
    if n > 0 { return n - 1 }
    -1
}

fn main() { println("{}", before(0)) }
```

```terminal
$ astry run main.ay
before 0
-1
```

The compiler reports an error instead of choosing in three cases:

- `-` starts the last line of a block that needs a value, and the line above is a call or an assignment that gives a number.
- `-` has a space after it, as in `- 1`, and starts the last line of a block that needs a value.
- `(` follows a function, or `[` follows an array, and both readings can have an effect.

The first case occurs in the next example. This function counts the failed searches and returns `-1` for them. An assignment also has a value, so the last two lines could mean `misses += (1 - 1)`:

```astry
let misses = 0

fn find(names str<>, wanted str) i32 {
    for i in 0..names.len() {
        if names.<i> == wanted { return i as i32 }
    }
    misses += 1
    -1
}
```

```terminal
$ astry check main.ay
[1;31merror[0m[1m: this can continue the line above or begin a new statement[0m

  main.ay:8:5
[1;34m  8 |[0m     -1
[1;34m    |[0m     [1;31m^[0m

  [1;32mfix[0m
    To begin a new statement, end the line above with `;`:

  [1;31m  7 -[0m [1;31m    misses += 1[0m
  [1;32m  7 +[0m [1;32m    misses += 1[0m[7;32m;[0m

  [1;32mor[0m
    To subtract, write it in parentheses:

  [1;31m  7 -[0m [1;31m    misses += 1[0m
  [1;31m  8 -[0m [1;31m    [0m[7;31m-1[0m
  [1;32m  7 +[0m [1;32m    misses += [0m[7;32m([0m[1;32m1[0m[7;32m - 1)[0m


1 error
```

Each `help` shows one meaning and the lines to change for it. Here, the first one is right:

```astry
let misses = 0

fn find(names str<>, wanted str) i32 {
    for i in 0..names.len() {
        if names.<i> == wanted { return i as i32 }
    }
    misses += 1;
    -1
}

fn main() {
    let names = <"Ann", "Ben">
    println("{} {}", find(names, "Ben"), find(names, "Eve"))
    println("{misses} failed")
}
```

```terminal
$ astry run main.ay
1 -1
1 failed
```

A calculation in parentheses can stand on one line or on several. Its meaning stays the same.

A calculated value that nothing uses is also an error. `_ =` discards a value on purpose:

```astry
let n = 5
_ = n - 1
```
