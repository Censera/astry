+++
title = "Variables"
description = "Variables, constants, and assignment."
weight = 2
+++

## let and const

`let` declares a variable that can get a new value. `const` declares a value that cannot change. The type follows the name and is optional.

```astry
let count = 0
let ratio f64 = 0.5
const LIMIT u32 = 100

count = count + 1
LIMIT = 5       // error: this is read-only and cannot change
```

## Embedding text

`embed("path")` reads a UTF-8 file at compile time and produces a `str`. The path must be a string literal. Relative paths start in the folder of the source file containing the expression. The file is read during `check` and `build`. A missing, unreadable or invalid UTF-8 file stops compilation.

```astry
const source = embed("main.ay")

fn main() {
    print(source)
}
```

This program prints its own source when saved as `main.ay`. The executable keeps the text even if the original file is moved or deleted. Rebuild to include later changes. Line endings, braces and zero bytes are preserved. You can also write `print(embed("message.txt"))` directly. Anyone with the executable can read the embedded contents, so keep secrets out of these files.

## Without a first value

A variable can be declared with only a type. The compiler makes sure that it has a value before it is read.

```astry
fn sign(n i32) i32 {
    let result i32
    if n < 0 { result = -1 } else { result = 1 }
    result
}
```

## Scope

A variable exists until the end of its block. A second `let` with the same name creates a new variable, which hides the first one.

```astry
fn main() {
    let n = 1
    let n = n + 1
    {
        let n = 10
        println("{n}")
    }
    println("{n}")
}
```

```terminal
$ astry run main.ay
10
2
```

## Outside functions

`let` and `const` can stand outside functions. The value must be known while compiling.

```astry
const NAMES = ["red", "green"]
let calls = 0

fn next() i32 {
    calls += 1
    calls
}
```
