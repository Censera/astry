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
| `promise` | A fact that the compiler can rely on | The one who promised it | Stops | Not checked |

- `require` and `promise` run before the body. `ensure` runs when the function returns.
- `result` is the returned value. It exists only in `ensure`.
- A function can have any number of conditions.
- A false `require` is reported at the call:

```astry
fn half(n i32) i32 require { n % 2 == 0 } {
    n / 2
}

fn main() {
    let n = 3
    print("{}\n", half(n))
}
```

```terminal
$ astry run main.ay
error: this call breaks the `require` at main.ay:1:20
  main.ay:7:19
```

`promise` gives the compiler a fact for faster code. When it is false in a release program, the behavior is undefined.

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
ok      adds
ok      grows
2 passed, 0 failed in 0.1 s
```

A test has no parameters and no result. Other code cannot call it, and `build` leaves it out of the program.
