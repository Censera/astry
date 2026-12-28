+++
title = "Astry"
+++

Astry is a compiled systems language. It frees memory automatically without a garbage collector, and gives access to raw memory where a program asks for it. Its compiler is written in Astry and uses LLVM.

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
        print("{}\n", area(shape))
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
| Libraries | Built-in functions, and functions of the C library | A standard library, packages |
| Language | The features on these pages | Generics, closures, threads |

## Links

- [Source code](https://github.com/Censera/astry)
- [Releases](https://github.com/Censera/astry/releases)
