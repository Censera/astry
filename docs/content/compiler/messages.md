+++
title = "Errors and advice"
description = "How to read the messages of the compiler."
weight = 5
+++

## Errors

```astry
fn main() {
    let v = <1, 2>
    for x in v { v.push(x) }
}
```

```terminal
$ astry check main.ay
error: `v` cannot change here, the loop still uses it

  main.ay:3:18
  3 |     for x in v { v.push(x) }
    |              -   ^ changed here
    |              |
    |              the loop uses it here

  why
    A change can move a value to another place in memory, or free it. What
    still uses the value would then read the wrong memory.

  fix
    To change it in every round, let the loop go over a `.copy()`.


1 error
```

- The first line says what is wrong.
- The line below gives the file, the line, and the column.
- `^` marks the error. `-` marks other places that explain it.
- `why` gives the reason for the rule. Common errors have it, and when several errors share a reason, only the first one shows it.
- `fix` shows a usual way to correct the error. Each `or` below it is another way, for a different intention.
- In a fix, a line with `-` is removed and a line with `+` is written instead, see [Statements and lines](@/language/first-program.md#statements-and-lines) for an example.
- For a name that does not exist, `fix` names the module that has it, or a similar name.

When a file has a syntax error, the other checks wait until it is fixed.

## Advice

`astry check` also shows advice for a program without errors. Each advice explains the reason, shows the change, and names what the change costs. Advice does not stop a build, and `build`, `run`, and `test` do not show it.

```astry
fn first(p ^i32<>) i32 { p^.<0> }

fn main() {
    let v = <1, 2>
    println("{}", first(&v))
}
```

```terminal
$ astry check main.ay
advice: `p` is only read, so `^const` is enough

  main.ay:1:10
  1 | fn first(p ^i32<>) i32 { p^.<0> }
    |          ^

  why
    With `^`, the function may change the value, so nothing else can use it
    during the call. This function only reads it. With `^const`, others can
    read the value at the same time.

  fix
    Write `^const` in the type:

    1 - fn first(p ^i32<>) i32 { p^.<0> }
    1 + fn first(p ^const i32<>) i32 { p^.<0> }

  turn off
    Write `only_read = false` under `[advice]` in `astry.toml`.


Checked 1 file in 57 ms
```

When a message shows several times, only the first one contains `why` and `turn off`.

| Advice | Reason | Name |
| --- | --- | --- |
| `^const` for a `^T` parameter that is only read | Others can read the value at the same time | `only_read` |
| A name for the function type in `fn<>(T) T<>` | An array of functions that return arrays is hard to read | `function_arrays` |
| A `reorder { }` block without float math | The block has no effect | `idle_reorder` |
| `.to_f32()` for `as f32` on an `f64` | `as` stops the program when `f32` cannot hold the value exactly | `exact_f32` |

### Turning advice off

`[advice]` in [`astry.toml`](@/compiler/projects.md#advice) turns an advice off for the whole project, by its name:

```toml
[advice]
only_read = false
```

Errors cannot be turned off.

### Advice about speed

`astry check` also reports what makes a loop slow when a change in the source can remove it.

```astry
fn scale(a ^i32<>, by i32) {
    for i in 0..a^.len() {
        a^.<i> = a^.<i> * by
    }
}

fn main() {
    let v = <1, 2, 3>
    scale(&v, 5)
    println("{}", v.<2>)
}
```

```terminal
$ astry check main.ay
advice: this loop checks for overflow in every round

  main.ay:3:18
  3 |         a^.<i> = a^.<i> * by
    |                  ^^^^^^^^^^^

  why
    After each of these calculations, the program checks that the result
    still fits into its type. This check stops the processor from
    calculating several numbers at once.

  fix
    If the result can never be too big, put it in `wrap { }`:

    3 -         a^.<i> = a^.<i> * by
    3 +         a^.<i> = wrap { a^.<i> * by }

  cost
    A result that is too big no longer stops the program.

  turn off
    Write `loop_overflow = false` under `[advice]` in `astry.toml`.


Checked 1 file in 51 ms
```

`cost` shows what the change takes away. The compiler does not make these changes itself, because they change what the program does.

| Advice | Change | Cost | Name |
| --- | --- | --- | --- |
| A loop checks for overflow in every round | `wrap { }` | A result that is too big no longer stops the program | `loop_overflow` |
| A loop checks for overflow again after every 4 rounds | `wrap { }` | A result that is too big no longer stops the program | `round_overflow` |
| A sum of `f32` or `f64` values adds one number at a time | `reorder { }` | The last digits of the result can change | `float_sum` |
| A `while` checks its indexes in every round | `for` with a range | None | `while_index` |

The advice appears only when nothing else in the loop prevents the improvement. Advice for loops inside other loops comes first. `astry check` uses the `cpu` value of `[release]` in `astry.toml`.
