+++
title = "Random numbers"
description = "Generate random numbers and repeatable sequences with std/random."
weight = 22
+++

`std/random` generates random numbers for games, simulations, and tests. The numbers come from SplitMix64, which is predictable, so they are not suitable for passwords, tokens, or cryptographic keys.

```astry
use std/random

fn main() {
    let rng = random::Generator::new(0)
    println("{}", rng.next())
}
```

```terminal
$ astry run main.ay
16294208416658607535
```

A generator stores one `u64`. Every seed is valid, also 0. Two generators with the same seed and the same calls give the same sequence.

The module also has one shared generator, which needs no variable:

| A generator | The shared one | Result |
| --- | --- | --- |
| `rng.seed(value)` | `random::seed(value)` | Starts again from a `u64` seed |
| `rng.next()` | `random::next()` | A `u64` |
| `rng.int(min, max)` | `random::int(min, max)` | An `i64` from `min` to `max`, including both. `min` must not be larger than `max` |
| `rng.float(min, max)` | `random::float(min, max)` | An `f64` from `min` up to, not including, `max`. `min` must be smaller than `max` |
| `rng.coin()` | `random::coin()` | `true` or `false` |
| `rng.chance(p)` | `random::chance(p)` | `true` with the probability `p`, from 0.0 to 1.0 |

Without a seed, the shared generator starts from the clock and the number of the process, so each run gives other numbers. C functions that call Astry from several threads can use it at the same time.
