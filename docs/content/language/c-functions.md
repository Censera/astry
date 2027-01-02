+++
title = "C functions"
description = "Calling C functions, being called by C, and sharing structs."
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
| `raw fn(a T) R` | `R (*)(T)`, see [Callbacks](#callbacks) |

Pointers can point to the numbers, the `bool`, and the structs of this table. Text, arrays, other structs, and enums cannot be passed directly. A C function can only return a `raw` pointer, because the compiler does not know what it points to.

The compiler cannot look into C. This is what it checks:

| Passed to C | Check |
| --- | --- |
| Numbers, `bool`, and structs | The types of the declaration |
| `^T` | The pointer points to a value that exists. How much memory C uses is not checked |
| `raw ^T` | Nothing about the memory, so the call stands inside `unsafe` |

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

- Fields can be integers, `bool`, `f32`, `f64`, `raw` pointers, `raw fn`, arrays, and other `ext struct` types.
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
    unsafe {
        _ = fputs(&text.<0>, file)
        println("{} bytes", ftell(file))
        _ = fclose(file)
    }
}
```

```terminal
$ astry run main.ay
5 bytes
```

Only `raw` pointers to a hidden struct are possible. Pointers to different hidden structs are different types, so they cannot be mixed up.

## Callbacks

Some C functions take another function and call it later. An `out fn` is written in Astry and offered to the outside, so C can call it:

```astry
ext fn qsort(items raw ^i32, count usize, size usize, order raw fn(a raw ^const i32, b raw ^const i32) i32)

out fn compare(a raw ^const i32, b raw ^const i32) i32 {
    unsafe { a^ - b^ }
}

fn main() {
    let list = <5, 3, 9>
    unsafe { qsort((&list.<0>) as raw ^i32, list.len(), 4, compare) }
    println("{} {} {}", list.<0>, list.<1>, list.<2>)
}
```

```terminal
$ astry run main.ay
3 5 9
```

- An `ext fn` comes from outside and never has a body. An `out fn` always has one.
- The name of an `ext fn` or an `out fn` without `( )` is its address. Other functions give a [function value](@/language/functions.md#functions-as-values), which C cannot call.
- The body follows all rules of Astry, and Astry code can call the function too.
- C sees the function under its own name, so this name can exist only once in the program.
- Its parameters and its result have the types of the [table above](#types), and its pointers are `raw`.

`raw fn(a T) R` is the type of such an address. The names of the parameters are only for the reader and can be left out. `type` gives the type a shorter name, and `None` means that there is no function:

```astry
type OnKey = raw fn(key i32)

ext struct Events { on_key OnKey, on_close raw fn() }

out fn show_key(key i32) { println("key {key}") }

fn main() {
    let events = Events { show_key, None }
    if events.on_close == None { println("nothing on close") }
    unsafe { events.on_key(32) }
}
```

```terminal
$ astry run main.ay
nothing on close
key 32
```

- A call through a `raw fn` needs `unsafe`, because the compiler cannot know whether the address is valid. Debug builds stop when it is `None`.
- A function in a field is called like a method, as in `events.on_key(32)`.
- `as` converts between `raw fn` types and `raw` pointers.

During a call to a C function, C can call every `out fn`. The compiler takes this into account: when one of them changes a value outside functions, no pointer to that value can be in use during the call.

Some libraries call back from another thread, for example to fill a sound buffer. The compiler does not check that two threads use the same value at the same time. Such a function must not use values outside functions that the rest of the program changes.

## Other names

`![name("..")]` above an `ext fn` or an `out fn` states the name that the function has in C, so it can have another name in Astry. A C function whose name begins with `_`, such as `_exit`, needs it:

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
