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
The functions below take `f64` values and return `f64`, except that the exponent in `powi` is a `u32`. To use an `f32` argument, widen it with `as f64`.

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

## Powers and logarithms

| Function | Result |
| --- | --- |
| `pow(base, exponent)` | Raises the base to an `f64` exponent. A zero exponent gives 1. |
| `exp(x)` | Raises Euler's number `E` to the power `x`. |
| `log(x)` | Natural logarithm of a positive value. |

Use `powi` for a nonnegative integer exponent and `pow` for a negative or fractional exponent. A negative finite base requires a whole exponent when the exponent is finite. Zero raised to a negative power and the logarithm of zero or a negative number stop the program. Large results can overflow to infinity.

```astry
use std/math

fn main() {
    println("{}", math::pow(2.0, -3.0))
    println("{}", math::log(math::exp(2.0)).round() as i32)
}
```

```terminal
$ astry run main.ay
0.125
2
```

## Trigonometry

Angles are in radians. Multiply degrees by `math::PI / 180.0` to convert them to radians.

| Function | Result |
| --- | --- |
| `sin(x)`, `cos(x)`, `tan(x)` | Sine, cosine and tangent of an angle. Infinite angles stop the program. |
| `asin(x)` | Inverse sine in [−π/2, π/2]. |
| `acos(x)` | Inverse cosine in [0, π]. |
| `atan(x)` | Inverse tangent in [−π/2, π/2]. |
| `atan2(y, x)` | Angle from the positive x-axis to the point (x, y), in [−π, π]. |

Both `asin` and `acos` accept values from −1 through 1. Values outside this range stop the program. The trigonometric functions propagate NaN.

Use `atan2` to preserve the quadrant and handle a vertical direction without dividing by zero. Pass the vertical component first.

```astry
use std/math { PI, atan2 }

fn main() {
    let angle = atan2(1.0, -1.0)
    println("{} degrees", (angle * 180.0 / PI).round() as i32)
}
```

```terminal
$ astry run main.ay
135 degrees
```

## Floating-point checks

The `f64` functions `is_finite(x)`, `is_infinite(x)` and `is_nan(x)` call the corresponding [float methods](@/language/types.md#float-classification). You can use the methods directly on both `f32` and `f64` without importing `std/math`.

## Integers

Both functions take two `u64` arguments and return a `u64`.

- `gcd(a, b)` returns the greatest common divisor. Two zeros give 0.
- `lcm(a, b)` returns the least common multiple. Either zero gives 0. Overflow stops the program.
