+++
title = "Debug and release"
description = "What each kind of build checks."
weight = 4
+++

`astry build` makes a debug program. `astry build --release` makes a release program. A debug program finds mistakes while the program is developed. A release program is optimized and leaves out some of the checks.

| | Debug | Release |
| --- | --- | --- |
| Optimized by LLVM | No | Yes |
| Integer result that does not fit | Stops | Wraps around |
| Float result that is infinite or not a number | Stops | Keeps that result |
| Calls that go too deep | Stops | Not checked |
| `promise` | Stops | Not checked |
| Mistakes with memory managed by hand | Stops | Not checked |
| `require` and `ensure` | Stops | Stops |
| Index outside an array or text | Stops | Stops |
| `pop()` of an empty dynamic array | Stops | Stops |
| Division by zero | Stops | Stops |
| Conversion that does not keep the value | Stops | Stops |

A program that stops shows the reason and the place:

```astry
fn main() {
    let numbers = <1, 2, 3>
    let i usize = numbers.len()
    println("{}", numbers.<i>)
}
```

```terminal
$ astry run main.ay
error: this index is outside this dynamic array
  main.ay:4:28
```

A false `promise`, overflow in `unchecked`, and a mistake in `unsafe` can cause undefined behavior in a release program. A debug program finds them when that part of the program runs.

[Settings](@/compiler/projects.md#settings) can keep the checks in release, or optimize a debug program.
