+++
title = "Conditions"
description = "Stating what a function needs and what it gives."
weight = 12
+++

A function can state conditions between its first line and its body.

```astry
fn item(numbers i32<>, i usize) i32
    require { i < numbers.len() }
    ensure { result >= 0 }
{
    let n = numbers.<i>
    if n < 0 { 0 } else { n }
}
```

| Condition | States | At fault when false | Debug | Release |
| --- | --- | --- | --- | --- |
| `require` | What the function needs | The caller | Stops | Stops |
| `ensure` | What the function gives | The function | Stops | Stops |

- `require` runs before the body. `ensure` runs when the function returns.
- `result` is the returned value. It exists only in `ensure`.
- A function can have any number of conditions.
- A false `require` is reported at the call:

```astry
fn half(n i32) i32 require { n % 2 == 0 } {
    n / 2
}

fn main(args str<>) i32 {
    println("{}", half(args.len() as i32 + 3))
    0
}
```

```terminal
$ astry run main.ay
error: this call breaks the `require` at main.ay:1:20
  main.ay:6:19
```

- `astry check` and `astry build` refuse a call that is known to break a `require`. The values must be known while compiling, such as numbers, text, `const` values, and [variables that never change](#mistakes-that-are-certain):

```astry
fn half(n i32) i32 require { n % 2 == 0 } {
    n / 2
}

fn main() {
    println("{}", half(3))
}
```

```terminal
$ astry check main.ay
[1;31merror[0m[1m: this call breaks the `require` at main.ay:1:20[0m

  main.ay:6:19
[1;34m  1 |[0m fn half(n i32) i32 require { n % 2 == 0 } {
[1;34m    |[0m                    [1;34m-------[0m [1;34mthis is false[0m
[1;34m  ...[0m
[1;34m  6 |[0m     println("{}", half(3))
[1;34m    |[0m                   [1;31m^^^^[0m [1;31m`n` is 3[0m


1 error
```

- A `bool` argument is not checked this way. `expect(false)` compiles and stops while it runs.

## Mistakes that are certain

A calculation or an index that stops the program each time is an error while compiling:

```astry
fn main() {
    let players = 0
    println("{}", 100 / players)
}
```

```terminal
$ astry check main.ay
error: this divides by zero

  main.ay:3:25
  3 |     println("{}", 100 / players)
    |                         ^^^^^^^ `players` is 0

  why
    Each time the program gets here, it would stop. The compiler already
    knows all values that are needed to see this, so it says it now.


1 error
```

- This covers division and remainder by zero, results and conversions that do not fit, shifts that are too large, indexes outside a fixed array, and `items.<items.len()>`.
- The compiler knows the value of a number, a `char`, or a `bool` in a variable that gets its value at its `let`, never changes, and has no pointer to it.
- Code that cannot run is not reported. In `if players != 0 { 100 / players }`, the division never happens.
- Everything that is not certain stays a check while the program runs.

## Tests

`![test]` marks a function as a test. `astry test` runs every test of a program, each in its own process. A test fails when it stops with an error.

```astry
fn expect(ok bool) require { ok } { }

![test]
fn adds() { expect(1 + 1 == 2) }

![test]
fn grows() {
    let v = <1>
    v.push(2)
    expect(v.len() == 2)
}
```

```terminal
$ astry test main.ay
[1;32mok[0m      adds in 26 ms
[1;32mok[0m      grows in 28 ms
[1;32m2 passed[0m, 0 failed in 58 ms
```

In a terminal, the last line shows the test that runs, and for how long after the first second. With `--jobs 4`, up to four tests run at the same time, and their results appear in the order in which they end. Use it only when the tests do not depend on the same file.

A test has no parameters and no result. Other code cannot call it, and `build` leaves it out of the program.
