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

fn main() {
    let n = 3
    println("{}", half(n))
}
```

```terminal
$ astry run main.ay
error: this call breaks the `require` at main.ay:1:20
  main.ay:7:19
```

- `astry check` and `astry build` refuse a call that is known to break a `require`. The values must be known while compiling, such as numbers, text, and `const` values:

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
error: this call breaks the `require` at main.ay:1:20

  main.ay:6:19
  1 | fn half(n i32) i32 require { n % 2 == 0 } {
    |                    ------- this is false
  ...
  6 |     println("{}", half(3))
    |                   ^^^^ `n` is 3


1 error
```

- A `bool` argument is not checked this way. `expect(false)` compiles and stops while it runs.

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
ok      adds in 1 ms
ok      grows in 1 ms
2 passed, 0 failed in 2 ms
```

In a terminal, the last line shows the test that runs, and for how long after the first second. With `--jobs 4`, up to four tests run at the same time, and their results appear in the order in which they end. Use it only when the tests do not depend on the same file.

A test has no parameters and no result. Other code cannot call it, and `build` leaves it out of the program.
