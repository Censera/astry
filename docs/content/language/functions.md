+++
title = "Functions"
description = "Declaring and calling functions."
weight = 4
+++

## Declaration

A function has a name, parameters, an optional result type, and a body.

```astry
fn add(a i32, b i32) i32 {
    a + b
}

fn greet(name str) {
    println("Hello, {name}")
}
```

The last expression of the body is the result. `return` leaves the function earlier:

```astry
fn first_even(numbers i32<>) i32 {
    for n in numbers {
        if n % 2 == 0 { return n }
    }
    -1
}
```

- `return` is the last statement of its block. It takes no `;`.
- A function with a result type must give a result on every path.
- The order of functions in a file does not matter.
- Each name is declared once. Two functions cannot share a name with different parameters.

## Parameters

A parameter cannot change inside the function. To change a value of the caller, the function takes a pointer:

```astry
fn double(n ^i32) {
    n^ = n^ * 2
}

fn main() {
    let count = 4
    double(&count)
    println("{count}")
}
```

```terminal
$ astry run main.ay
8
```

Numbers are copied into a parameter. Text and dynamic arrays are lent to the function, see [Ownership](@/language/ownership.md).

## Built-in functions

| Function | Description |
| --- | --- |
| `print(text)` | Writes to standard output |
| `println(text)` | Writes to standard output and ends the line. Without a text, it writes an empty line |
| `eprint(text)` `eprintln(text)` | The same as `print` and `println`, but writes to standard error |
| `read_file(path)` | Reads a file. The result is `ReadResult::ok(bytes)` or `ReadResult::failed` |
| `write_file(path, bytes)` | Writes a file. The result is `true` when it worked |
| `run(words)` | Starts another program and waits for it. The result is its exit code |

```astry
fn main() {
    match read_file("missing.txt") {
        ReadResult::ok(bytes) -> println("{} bytes", bytes.len()),
        ReadResult::failed -> println("cannot read the file")
    }
}
```

```terminal
$ astry run main.ay
cannot read the file
```

There is no standard library yet. Other functions can come from C, see [C functions](@/language/c-functions.md).
