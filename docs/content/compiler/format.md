+++
title = "Format"
description = "Writing every file in the one style of Astry."
weight = 8
+++

`astry format` rewrites the files of a project in one style. The style has no settings.

```sh
astry format
astry format src/main.ay
astry format --check
```

Without a file, the command formats the main file and every file that it imports, directly or through other files. With a file, it formats only that file. Files that already have the style are not written again.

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
advice: the name of a constant is written in capital letters with `_` between words
  main.ay:1:7
  1 | const limit = 3
    |       ^^^^^
  help: call it `LIMIT`
  1 - const limit = 3
  1 + const LIMIT = 3

advice: the spaces here do not follow the style
  main.ay:4:10
  4 |     let a=1
    |          ^
  help: write it this way
  4 -     let a=1
  4 +     let a = 1

error: 2 places in 1 file to change
```

## Names

| Name | Style | Example |
| --- | --- | --- |
| Functions, variables, fields, variants, and constants inside functions | Small letters, `_` between words | `move_player` |
| Constants outside functions | Capital letters, `_` between words | `MAX_SPEED` |
| Types | A capital letter for each word | `PlayerState` |

`astry format --check` reports other names. `astry format` does not change them, because other programs can use a `pub` name. The fix shows the line where the name is declared. The places that use the name need the same change.

The rule includes functions from C. [`![name("..")]`](@/language/c-functions.md#other-names) keeps the name that the function has in C:

```astry
![name("abs")]
ext fn positive(n i32) i32

fn main() { println("{}", positive(-3)) }
```

## Layout

- A line has up to 100 characters. Longer lines are split. Text and comments are never split, so a line that contains them can stay longer.
- Each level is indented by 4 spaces.
- Each statement has its own line, and `;` is removed where it has no effect. A `;` before `}` stays when it hides the value of the block.
- A block with one statement can stay on one line. A block that is written over several lines stays that way.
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
