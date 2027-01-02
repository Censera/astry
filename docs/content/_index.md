+++
title = "Astry"
+++

Astry is a compiled systems language. Each value has one owner, and its memory is freed when the owner ends, without a garbage collector. The compiler checks [ownership](@/language/ownership.md) and [pointers](@/language/pointers.md), so it reports the use of a value that was moved or freed before the program runs.

Programs can also [manage memory](@/language/manual-memory.md) themselves inside `unsafe`, where debug builds look for mistakes. The compiler is written in Astry and uses LLVM.

```astry
enum Shape {
    circle(f64),
    rect { w f64, h f64 }
}

fn area(shape Shape) f64 {
    match shape {
        Shape::circle(r) -> 3.14 * r * r,
        Shape::rect { w, h } -> w * h
    }
}

fn main() {
    let shapes = <Shape::circle(1.0), Shape::rect { w = 2.0, h = 3.0 }>
    for shape in shapes {
        println("{}", area(shape))
    }
}
```

```terminal
$ astry run main.ay
3.14
6.0
```

## Start

1. [Install](@/compiler/install.md) the compiler.
2. Write the [first program](@/language/first-program.md).
3. Create a [project](@/compiler/projects.md).

## Status

Astry is before `v1.0.0`. Later versions can change the language.

| Area | Supported | Not yet supported |
| --- | --- | --- |
| Systems | Linux on x86-64 | Windows, macOS, other processors |
| Tools | `clang` is needed to build programs | Building without other tools |
| Libraries | Built-in functions, and functions and structs of C libraries | A standard library, packages |
| Language | The features on these pages | General type argument inference, closures |

## Links

- [Source code](https://github.com/Censera/astry)
- [Releases](https://github.com/Censera/astry/releases)
