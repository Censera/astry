+++
title = "C functions"
description = "Calling functions that are written in C."
weight = 15
+++

`ext fn` declares a function that exists in C. After that, it is called like any other function.

```astry
ext fn sqrt(x f64) f64
ext fn abs(n i32) i32

fn main() {
    println("{} {}", sqrt(16.0), abs(-3))
}
```

```terminal
$ astry run main.ay
4.0 3
```

Programs are linked with the C standard library and the C math library. A project can add other libraries in [`astry.toml`](@/compiler/projects.md#libraries). When a function does not exist, the build stops with an error at its declaration.

## Types

| Astry | C |
| --- | --- |
| `i8` to `i64` | `int8_t` to `int64_t` |
| `u8` to `u64` | `uint8_t` to `uint64_t` |
| `isize` `usize` | `ptrdiff_t` `size_t` |
| `f32` `f64` | `float` `double` |
| `bool` | `bool` |
| `^T` `raw ^T` | `T *` |
| `^const T` `raw ^const T` | `const T *` |

Pointers can point to the numbers and `bool` of this table. Text, vectors, structs, enums, and arrays cannot be passed directly, and neither can functions. A C function can only return a `raw` pointer, because the compiler does not know what it points to.

The compiler trusts the declaration. When it does not match the C function, the behavior is undefined.

## Text

C text ends in a zero byte, and a `str` does not. This function makes a copy with a zero at its end:

```astry
ext fn puts(text raw ^const u8) i32

fn show(text str) {
    let bytes = text.bytes()
    bytes.push(0)
    _ = puts((&bytes.<0>) as raw ^const u8)
}

fn main() {
    show("from C")
}
```

```terminal
$ astry run main.ay
from C
```

The pointer is valid until `bytes` changes or ends. C must not keep it.
