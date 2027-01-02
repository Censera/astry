+++
title = "Format"
description = "Writing every file in the one style of Astry."
weight = 8
+++

`astry format` rewrites the files of a project in one style. The style has no settings.

```sh
astry format
astry format src/main.ay
astry format src/ tests/
astry format --check
```

Without a file, the command formats the main file and every file that it imports, directly or through other files. With files and folders, it formats only those. Files that already have the style are not written again.

In a folder, the command formats every `.ay` file, also in the folders inside it. It skips links to folders, folders with the name `target`, and names that begin with a dot.

A file is changed only when the result is the same program with the same comments. `astry format` reads the result again to check this. When a file has a syntax error, no file is changed.

## Checks

`astry format --check` changes no file. It shows every place that does not have the style as [advice](@/compiler/messages.md), with the rule and the fix. The command fails when it finds such a place, so that a script can use it.

```astry
const limit = 3

fn main() {
    let a=1
    println("{}", a + limit)
}
```

```terminal
$ astry format --check main.ay
[1;33madvice[0m[1m: the name of a constant is written in capital letters with `_` between words[0m

  main.ay:1:7
[1;34m  1 |[0m const limit = 3
[1;34m    |[0m       [1;33m^^^^^[0m

  [1;34mwhy[0m
    The form of a name shows what it is: `move_player` is a function,
    `MAX_SPEED` is a constant, and `PlayerState` is a type. `astry format`
    does not change names, because other programs can use them.

  [1;32mfix[0m
    Call it `LIMIT`:

  [1;31m  1 -[0m [1;31mconst [0m[7;31mlimit[0m[1;31m = 3[0m
  [1;32m  1 +[0m [1;32mconst [0m[7;32mLIMIT[0m[1;32m = 3[0m


[1;33madvice[0m[1m: the spaces here do not follow the style[0m

  main.ay:4:10
[1;34m  4 |[0m     let a=1
[1;34m    |[0m          [1;33m^[0m

  [1;34mwhy[0m
    All Astry code has one style, so code from others is as easy to read as
    your own. `astry format` makes this change for you.

  [1;32mfix[0m
    Write it this way:

  [1;31m  4 -[0m [1;31m····let·a[0m[7;31m=[0m[1;31m1[0m
  [1;32m  4 +[0m [1;32m····let·a[0m[7;32m·=·[0m[1;32m1[0m


error: 2 places in 1 file to change
```

When only the spaces of a line change, the fix shows `·` for a space and `→` for a tab. The rules have no settings, so that all Astry code looks the same.

## Names

| Name | Style | Example |
| --- | --- | --- |
| Functions, variables, fields, and constants inside functions | Small letters, `_` between words | `move_player` |
| Constants outside functions | Capital letters, `_` between words | `MAX_SPEED` |
| Types and variants | A capital letter for each word | `PlayerState`, `Key::Escape` |

`astry format --check` reports other names. `astry format` does not change them, because other programs can use a `pub` name. The fix shows the line where the name is declared. The places that use the name need the same change.

The rule includes functions from C. [`![name("..")]`](@/language/c-functions.md#other-names) keeps the name that the function has in C:

```astry
![name("abs")]
ext fn positive(n i32) i32

fn main() { println("{}", positive(-3)) }
```

## Nested indexes

`astry format --check` reports an index that contains both another index and a calculation or `as`. `astry format` does not change it, because the fix is a variable with a name:

```astry
fn main() {
    let v = <2, 5>
    println("{}", v.<v.<0> as usize - 1>)
}
```

```terminal
$ astry format --check main.ay
[1;33madvice[0m[1m: this index holds another index and a calculation[0m

  main.ay:3:21
[1;34m  3 |[0m     println("{}", v.<v.<0> as usize - 1>)
[1;34m    |[0m                     [1;33m^[0m

  [1;34mwhy[0m
    The reader has to follow two indexes and a calculation at the same time.
    A name for the inner value says what it is.

  [1;32mfix[0m
    Give the inner value a name with `let`.


error: 1 place in 1 file to change
```

## Layout

- A line has up to 100 characters. Longer lines are split. Text and comments are never split, so a line that contains them can stay longer.
- A line has up to 120 characters when it is one of several rows with the same shape. Rows are the arms of a `match`, the arrays and structs in an array with one item per line, and `const` lines directly below each other.
- Each level is indented by 4 spaces.
- Each statement has its own line, and `;` is removed where it has no effect. A `;` before `}` stays when it hides the value of the block.
- A block with one statement can stay on one line. A block that is written over several lines stays that way.
- A block that contains another block has several lines. Only the innermost block can stay on one line.
- A `match` with three or more arms has one arm per line.
- In an `if` with three or more branches, every block has several lines. The `if` can stay on one line when it ends with `else` and every branch is only a value of up to 20 characters, as in `if n > 2 { 1 } else if n > 1 { 2 } else { 3 }`.
- `and` and `or` in one calculation get `( )`, as in `(a and b) or c`. The result of the calculation stays the same.
- `else` stands on the line of the `}` before it.
- A list that does not fit on one line begins on a new line, and its closing bracket has its own line. The last item has no comma.
- An operator between two values stands at the end of a line, not at the start. A `-` that [starts a new statement](@/language/first-program.md#statements-and-lines) stays at the start of its line.
- When a calculation is a whole statement, its lines have the same indentation. After `=`, `return`, or `if`, the lines that continue it are indented once more.
- There is at most one empty line in a row. Functions outside `apply` have an empty line between them.
- `use` lines are sorted by module, and the names inside `{ }` are sorted too. Capital letters come before small letters.

[Conditions](@/language/conditions.md) of a function are indented, and the body begins on its own line. A single condition can stay on the line of `fn` when it fits:

```astry
fn part(whole i32, by i32) i32
    require { by > 0 }
    ensure { result <= whole }
{
    whole / by
}

fn half(n i32) i32 require { n % 2 == 0 } { n / 2 }

fn main() { println("{} {}", part(9, 3), half(8)) }
```
