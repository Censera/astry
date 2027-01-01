+++
title = "Random numbers"
description = "Generate random numbers and repeatable sequences with std/random."
weight = 21
+++

Use `std/random` for games, simulations and tests. SplitMix64 is predictable. Never use it for passwords, tokens or cryptographic keys.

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

A local generator stores one `u64`. Every seed is valid, including zero. Two generators with the same seed and the same calls produce the same sequence. Use a separate generator for each worker when the sequence must be repeatable.

| Local generator | Shared generator | Result |
| --- | --- | --- |
| `rng.seed(value)` | `random::seed(value)` | Restart from a `u64` seed |
| `rng.next()` | `random::next()` | A `u64` |
| `rng.int(min, max)` | `random::int(min, max)` | An `i64` including both endpoints, with `min <= max` |
| `rng.float(min, max)` | `random::float(min, max)` | An `f64` from `min` inclusive to `max` exclusive, with finite bounds and `min < max` |
| `rng.coin()` | `random::coin()` | A random `bool` |
| `rng.chance(p)` | `random::chance(p)` | A `bool` with probability `p` of being true, where `0.0 <= p <= 1.0` |

The shared generator uses the monotonic clock and process ID on its first draw unless you seed it first. A mutex protects each call. Thread scheduling determines which worker gets each result.
