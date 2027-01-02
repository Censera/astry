+++
title = "Math"
description = "Scalar and integer calculations with the standard math module."
weight = 17
+++

Write `use std/math` to use the standard math module. You can select individual names and still qualify the rest with `math::`.

```astry
use std/math { clamp, lerp }

fn main() {
    let progress = clamp(0.75, 0.0, 1.0)
    let width = lerp(0.0, 320.0, progress)
    println("Width: {}", width as i32)
    println("GCD: {}", math::gcd(320, 240))
}
```

```terminal
$ astry run main.ay
Width: 240
GCD: 80
```

## Real numbers

The constants `PI`, `TAU` and `E` have type `f64`.
The functions below take finite `f64` values and return `f64`, except that the exponent in `powi` is a `u32`. To use an `f32` argument, widen it with `as f64`.

| Function | Result |
| --- | --- |
| `abs(x)`, `sign(x)` | Magnitude, or the sign as −1, 0 or 1 |
| `min(a, b)`, `max(a, b)` | Smaller or larger value |
| `clamp(x, low, high)` | Limits x to the inclusive range. Requires low ≤ high |
| `sqrt(x)` | Square root. Negative numbers fail the precondition |
| `powi(base, exponent)` | Nonnegative integer power. A zero exponent gives 1, including for a zero base |
| `floor(x)`, `ceil(x)` | Round down or up |
| `round(x)`, `trunc(x)` | Round to nearest with ties away from zero, or toward zero |
| `lerp(a, b, t)` | Linear interpolation from a to b. Values of t outside [0, 1] extrapolate |

## Floating-point checks

Use `is_finite(x)`, `is_infinite(x)` and `is_nan(x)` to classify an `f64` value. Each returns a `bool`.

## Integers

Both functions take two `u64` arguments and return a `u64`.

- `gcd(a, b)` returns the greatest common divisor. Two zeros give 0.
- `lcm(a, b)` returns the least common multiple. Either zero gives 0. Overflow stops the program.
