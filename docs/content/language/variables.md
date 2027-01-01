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
LIMIT = 5       // error: `LIMIT` is a `const`, so it cannot change
```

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

A name consists of English letters, digits, and `_`. It cannot begin with a digit or with `_`. Names with `_` in front are reserved for the language.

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
