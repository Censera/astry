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
- `_` in place of a parameter name marks a value that the function does not use: `fn on_click(_ i32, y i32)`. Several parameters can be `_`.

## Parameters

A number, a `bool`, a `char`, or a type that contains only these is copied into its parameter. The function can change its copy, and the value of the caller stays the same. To change a value of the caller, the function takes a pointer:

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

Text and dynamic arrays are lent to the function, which can only read them, see [Ownership](@/language/ownership.md).

## Generic functions

Write type parameters in brackets after the function name. Supply the types in the same order when calling the function or taking it as a value.

```astry
fn identity[T](value own T) T { value }

fn main() {
    let number = identity[i32](42)
    let echo = identity[str]
    println("{} {}", number, echo("hello"))
}
```

Astry checks the body for each combination of types you use. Repeated calls with the same types share one compiled function. Here `own T` transfers ownership of a string and copies an integer. A plain `T` follows the usual lending rules.

Type arguments are required, even when the argument values make the types clear. [Structs, enums and their methods](@/language/structs-and-enums.md#generic-types) can also use type parameters.

## Functions as values

The name of a function without `( )` is a value. It can be passed to another function, stored, and called later:

```astry
fn add_two(x i32) i32 { x + 2 }
fn double(x i32) i32 { x * 2 }

fn twice(n i32, f fn(i32) i32) i32 { f(f(n)) }

fn main() {
    println("{}", twice(5, add_two))
    let f = double
    println("{}", f(4))
}
```

```terminal
$ astry run main.ay
9
8
```

`fn(T) T` is the type of a function that takes a value and gives a result, where each `T` stands for some type, as in `fn(i32) i32` or `fn(str) usize`. `fn(T)` gives no result, and `fn()` also takes nothing. Parameters can have names, which are only for the reader, and `type` gives the type a shorter name:

```astry
type Change = fn(amount i32) i32

struct Button { name str, on_click fn() }

fn greet() { println("hello") }

fn main() {
    let button = Button { "ok", greet }
    button.on_click()
}
```

```terminal
$ astry run main.ay
hello
```

- A `fn` value always points to a function, so a call needs no check. It cannot be `None`.
- A function in a field is called like a method: `button.on_click()`. A type cannot have a method with the same name as such a field.
- The types must match exactly, including `own` and `^const`.
- When a function returns a pointer, its type can state where the pointer comes from: `fn(a ^Item, b ^Item) ^str from a`.
- `Item::size` is the value of a function in `apply`. Its first parameter is `self`.
- Function values cannot be compared.
- A function value has one owner, like a text. A parameter of a `fn` type is lent, `own` keeps the value, and `.copy()` makes a second one. See [Ownership](@/language/ownership.md).
- Built-in functions, such as `println`, are not values.

`?fn` is a function value that may be `None`. As with [optional pointers](@/language/pointers.md#optional-pointers), a call needs a check first:

```astry
struct Button { name str, on_click ?fn() }

fn greet() { println("hello") }

fn click(button Button) {
    if button.on_click != None {
        button.on_click()
    } else {
        println("{} does nothing", button.name)
    }
}

fn main() {
    click(Button { "ok", greet })
    click(Button { "cancel", None })
}
```

```terminal
$ astry run main.ay
hello
cancel does nothing
```

`fn<>(T) T` is a dynamic array of functions, and `fn[n](T) T` is an array of `n` functions. The mark stands directly after `fn`, because after the result it belongs to the result: `fn(T) T<>` is one function that returns an array.

```astry
fn triple(n i32) i32 { n * 3 }

fn main() {
    let steps fn<>(i32) i32 = <triple>
    steps.push(x |-> x + 1)
    let n = 5
    for step in steps { n = step(n) }
    println("{n}")
}
```

```terminal
$ astry run main.ay
16
```

For functions that can be `None`, name the type first: `type Step = ?fn(i32) i32`, then `Step<>`.

A call through a function value counts as a call to every function with the same type that the program uses as a value. When one of them changes a value outside functions, no pointer to that value can be in use during the call.

### Lambdas

A lambda is a function without a name, written where the value is needed. It consists of the parameters, `|->`, and the body:

```astry
fn twice(n i32, f fn(i32) i32) i32 { f(f(n)) }

fn sum(items i32<>, add fn(i32, i32) i32) i32 {
    let total = 0
    for item in items { total = add(total, item) }
    total
}

fn main() {
    println("{}", twice(5, x |-> x + 2))
    println("{}", sum(<1, 2, 3>, (a, b) |-> a + b))
    println("{}", twice(3, x |-> {
        let half = x / 2
        x + half
    }))
}
```

```terminal
$ astry run main.ay
9
6
6
```

| Form | Parameters |
| --- | --- |
| `x \|-> x + 2` | One value |
| `(a, b) \|-> a + b` | Several values |
| `() \|-> 5` | None |
| `_ \|-> 5` | One value that is ignored |
| `(x i32) \|-> x + 2` | One value with its type |

The value of the body is the result. The types of the parameters and the result come from the place that takes the lambda. A variable without a type does not provide them, so the parameters need types there:

```astry
fn main() {
    let add_two = (x i32) |-> x + 2
    println("{}", add_two(4))
}
```

```terminal
$ astry run main.ay
6
```

- `return` inside a lambda leaves the lambda. It needs a known result type, as in `let f fn(i32) i32 = x |-> { ... }`.
- The rules for [ownership](@/language/ownership.md) are the same as in a function. A parameter that keeps its value takes `own` from the expected type, or states it: `(text own str) |-> text`.
- C functions cannot call a lambda.

### Outside variables

A lambda can use the variables of the function around it. What it can do with them depends on who receives the lambda.

A lambda written in a call is **lent** when the parameter has no `own`. It reads and changes the variables themselves:

```astry
fn each(items i32<>, f fn(i32)) { for item in items { f(item) } }

fn main() {
    let limit = 1
    let sum = 0
    each(<1, 2, 3>, x |-> { if x > limit { sum += x } })
    println("{sum}")
}
```

```terminal
$ astry run main.ay
5
```

Every other lambda is **kept**: in a variable, in a field, as a result, or for a parameter with `own`. It takes the values with it, so it still works after the function around it has ended:

```astry
struct Button { on_click fn() }

fn button(on_click own fn()) Button { Button { on_click } }

fn greeting(name own str) fn(str) str { word |-> word .. " " .. name }

fn main() {
    let greet = greeting("Ann")
    println("{}", greet("hello"))
    let text = "clicked"
    let ok = button(() |-> println(text))
    ok.on_click()
}
```

```terminal
$ astry run main.ay
hello Ann
clicked
```

| | Lent lambda | Kept lambda |
| --- | --- | --- |
| Reads outside variables | Yes | Yes, its own values |
| Changes outside variables | Yes | No |
| Uses outside pointers | Yes | No |
| Can be stored or returned | No | Yes |

- A kept lambda copies numbers. Text, arrays, and other values that own memory are handed on to it. To use such a value afterwards, copy it into a new variable before the lambda, and use that variable in the lambda.
- Copies of a kept lambda share its values. The values end with the last copy, so a [`drop`](@/language/manual-memory.md#drop) runs once.
- A function can replace the place it was called from, as in `button.on_click(&button)`. It stays valid until its call ends.
- While a call uses a lent lambda, the other arguments cannot point to a variable that the lambda changes.
- A lambda that itself takes a function without `own` can read outside variables, but not change them.
- A function that receives a lent `fn` can call it and pass it on. It cannot store, copy, or return it.

Functions for C have their own type, `raw fn`, see [Callbacks](@/language/c-functions.md#callbacks).

## Standard io

The compiler imports `std/io` automatically. Use `input` for a prompt, or `read_line` to tell an empty line apart from the end of input.

```astry
fn main() {
    let name = input("Name: ")
    io::println("Hello, {name}!")
}
```

### Reading from a descriptor

`io::read(fd)` reads one UTF-8 line from an `i32` file descriptor. It removes a final LF or CRLF and leaves the descriptor open. `read_line()` is shorthand for `io::read(STDIN)`.

```astry
fn main() {
    match io::read(STDIN) {
        LineResult::ok(line) -> println(line),
        LineResult::eof -> println("End of input"),
        LineResult::failed -> eprintln("Cannot read input")
    }
}
```

Both functions return a `LineResult` with one of three outcomes.

- `LineResult::ok(line)` includes empty lines and a final line without a newline.
- `LineResult::eof` means there is no more input.
- `LineResult::failed` means the descriptor reported a read error.

Both functions convert the line with `str::from`. Invalid UTF-8 stops the program.

`input(prompt)` writes the prompt immediately and returns the line as a `str`. It returns `""` at the end of input and stops on a read error or invalid UTF-8.

`print` and `println` collect their output and write it in larger parts. In a terminal, each finished line appears immediately. The output is also written before a read from standard input, before output to standard error, before `process::run` and `process::spawn`, and at the end of the program. `flush()` writes it at any other point. C functions such as `printf` use the same buffer, so the order is kept.

| Function | Description |
| --- | --- |
| `print(text)` | Writes to standard output |
| `println(text)` | Writes to standard output and ends the line. Without a text, it writes an empty line |
| `eprint(text)` `eprintln(text)` | The same as `print` and `println`, but writes to standard error |
| `format(text)` | Writes nothing and returns the finished text as a `str` |

### Writing literal text

`io::write(fd, text)` writes the text exactly as given, including braces, without adding a newline. The public `i32` descriptors are `STDIN` (0), `STDOUT` (1) and `STDERR` (2). You can also qualify them as `io::STDIN`, `io::STDOUT` and `io::STDERR`.

```astry
fn main() {
    if not io::write(STDOUT, "Hello") { return }
    _ = io::write(io::STDOUT, " {name}\n")
}
```

```terminal
$ astry run main.ay
Hello {name}
```

`write` returns `true` when all bytes were written and `false` on a reported write error. Some bytes may already have been written before the error. Check the result or explicitly discard it with `_ =`.

Use `io::read_bytes(fd)` to read from the current position through EOF. It returns `BytesResult::ok(bytes)` or `BytesResult::failed`. Use `io::write_bytes(fd, bytes)` to write a `u8<>` and get a `bool`. Neither function closes the descriptor. See [files and directories](@/language/fs.md) for opening and closing files.

## Standard library functions

Import [`std/process`](@/language/process.md) to start programs. `process::run(words)` waits for the child and returns its exit code.

Import [`std/fs`](@/language/fs.md) to read and write files.

```astry
use std/fs

fn main() {
    match fs::read("missing.txt") {
        fs::ReadResult::ok(bytes) -> println("{} bytes", bytes.len()),
        fs::ReadResult::failed -> println("cannot read the file")
    }
}
```

```terminal
$ astry run main.ay
cannot read the file
```

Other functions can come from C, see [C functions](@/language/c-functions.md).
