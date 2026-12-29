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

`fn(i32) i32` is the type of a function that takes an `i32` and gives an `i32`. `fn(i32)` gives no result. Parameters can have names, which are only for the reader, and `type` gives the type a shorter name:

```astry
type Change = fn(amount i32) i32

struct Button { name str, on_click fn() }

fn greet() { println("hello") }

fn main() {
    let button = Button { "ok", greet };
    (button.on_click)()
}
```

```terminal
$ astry run main.ay
hello
```

- A `fn` value always points to a function, so a call needs no check. It cannot be `None`.
- A function in a field is called with parentheses around the field.
- The types must match exactly, including `own` and `^const`.
- When a function returns a pointer, its type can state where the pointer comes from: `fn(a ^Item, b ^Item) ^str from a`.
- `Item::size` is the value of a function in `apply`. Its first parameter is `self`.
- Function values cannot be compared.
- Built-in functions, such as `println`, are not values.

`?fn` is a function value that may be `None`. As with [optional pointers](@/language/pointers.md#optional-pointers), a call needs a check first:

```astry
struct Button { name str, on_click ?fn() }

fn greet() { println("hello") }

fn click(button Button) {
    if button.on_click != None {
        (button.on_click)()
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

- A lambda can use its own parameters, values outside functions, and other functions. It cannot use variables of the function around it.
- `return` inside a lambda leaves the lambda. It needs a known result type, as in `let f fn(i32) i32 = x |-> { ... }`.
- The rules for [ownership](@/language/ownership.md) are the same as in a function. A parameter that keeps its value takes `own` from the expected type, or states it: `(text own str) |-> text`.
- C functions cannot call a lambda.

Functions for C have their own type, `raw fn`, see [Callbacks](@/language/c-functions.md#callbacks).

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
