+++
title = "C functions"
description = "Calling functions that are written in C, and sharing structs with them."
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
| `u8` | `char` |
| `i64` `u64` | `long` `unsigned long` |
| `f32` `f64` | `float` `double` |
| `bool` | `bool` |
| `^T` `raw ^T` | `T *` |
| `^const T` `raw ^const T` | `const T *` |
| An `ext struct` | The same struct in C |

Pointers can point to the numbers, the `bool`, and the structs of this table. Text, arrays, other structs, and enums cannot be passed directly, and neither can functions. A C function can only return a `raw` pointer, because the compiler does not know what it points to.

The compiler trusts the declaration. When it does not match the C function, the behavior is undefined.

## Structs

An `ext struct` has the layout that C uses, so it can be passed to C functions and returned from them, by value or through a pointer:

```astry
ext struct Division { quotient i32, remainder i32 }

ext fn div(number i32, by i32) Division

fn main() {
    let found = div(17, 5)
    println("{} {}", found.quotient, found.remainder)
}
```

```terminal
$ astry run main.ay
3 2
```

Only the types and the order of the fields must match the C struct. The names can differ.

- Fields can be integers, `bool`, `f32`, `f64`, `raw` pointers, arrays, and other `ext struct` types.
- `apply` works as for other structs, except for `drop`. To free something at the end, put the `ext struct` in another struct and write `drop` there.
- A C enum is passed as `i32`, or as the type that the C compiler uses for it.
- Unions and bit fields are not supported.

`![size(8)]` states the size in bytes that the struct has in C. When the size in Astry differs, the compiler reports an error:

```astry
![size(8)] // error: `Division` has 12 bytes, not 8
ext struct Division { quotient i32, remainder i32, rest i32 }
```

### Hidden structs

Some C libraries only give out pointers to a struct, and do not say what is inside. An `ext struct` without fields declares such a struct:

```astry
ext struct FILE
type File = raw ^FILE

ext fn tmpfile() File
ext fn fputs(text ^const u8, file File) i32
ext fn ftell(file File) i64
ext fn fclose(file File) i32

fn main() {
    let file = tmpfile()
    let text = "hello".to_c()
    _ = fputs(&text.<0>, file)
    println("{} bytes", ftell(file))
    _ = fclose(file)
}
```

```terminal
$ astry run main.ay
5 bytes
```

Only `raw` pointers to a hidden struct are possible. Pointers to different hidden structs are different types, so they cannot be mixed up.

## Other names

`![name("..")]` states the name that a function has in C, so it can have another name in Astry:

```astry
![name("abs")]
ext fn positive(n i32) i32

fn main() { println("{}", positive(-3)) }
```

```terminal
$ astry run main.ay
3
```

## Memory

When a C function gets a `raw ^T` to memory from `alloc`, debug builds treat this memory as filled from that place on, because C can write to it. For a `raw ^const T`, nothing changes.

## Text

C text ends in a zero byte, and a `str` does not. `to_c()` makes a copy with a zero at its end, as `u8<>`:

```astry
ext fn puts(text ^const u8) i32

fn main() {
    let text = "from C".to_c()
    _ = puts(&text.<0>)
}
```

```terminal
$ astry run main.ay
from C
```

- The copy is freed at the end like any other dynamic array, and the pointer is valid until then. C must not keep it.
- A `raw` parameter needs `(&text.<0>) as raw ^const u8`.
- `to_c()` stops the program when the text has a zero byte inside, because C would end the text there.

`str::from_c(p)` turns a text from C into a `str`. It copies the bytes up to the zero, so the result stays valid when C changes or frees its own text:

```astry
ext fn strerror(number i32) raw ^const u8

fn reason(number i32) str {
    unsafe { str::from_c(strerror(number)) }
}

fn main() { println(reason(2)) }
```

```terminal
$ astry run main.ay
No such file or directory
```

- It works only inside `unsafe`, because the compiler cannot know whether the text ends in a zero byte.
- It stops the program when the pointer is `None`, or when the text is not valid UTF-8.
- Some C functions return text that the program must free. Copy it first, then call the function of the library that frees it.
