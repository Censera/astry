+++
title = "Pointers"
description = "Reading and changing a value from another place."
weight = 11
+++

## Basics

| Form | Meaning |
| --- | --- |
| `^T` | The type of a pointer that can read and change a `T` |
| `^const T` | The type of a pointer that can only read a `T` |
| `&x` | A pointer to `x` |
| `p^` | The value that `p` points to |

```astry
fn main() {
    let x = 5
    let p = &x
    p^ = p^ + 1
    println("{x}")
}
```

```terminal
$ astry run main.ay
6
```

`^T` and `^const T` always point to a value, there is no null for them. A pointer that may point to nothing has [another type](#optional-pointers). A `^T` can be passed where a `^const T` is expected, but not the other way around.

The compiler knows where each pointer comes from. A pointer cannot be used after its value ended, and it cannot be stored in a struct, an enum, or an array.

```astry
let x = 1
let p = &x
{
    let y = 2
    p = &y
}
println("{}", p^)      // error: `y` has ended with its block, so nothing can point to it
```

## Many readers or one writer

A value has any number of readers or exactly one writer, never both at the same time.

```astry
let numbers = <1, 2, 3>
let first = &numbers.<0>
numbers.push(4)             // error: `numbers` cannot change here, `first` still uses it
println("{}", first^)
```

`push` can move the items to other memory, and `first` would point to the old place. A pointer counts from its creation to its last use. Without the last line, the example is correct.

- `^const T` reads, `^T` writes.
- Different fields of a struct count as different values. All items of a fixed or dynamic array count as one value.
- The rule also holds in a call: two arguments cannot point to the same value when one of them can change it.

```astry
fn move_one(from ^i32<>, to ^i32<>) {
    to^.push(from^.pop())
}

fn main() {
    let a = <1, 2>
    move_one(&a, &a)        // error: `a` cannot change here, the same expression still uses it
}
```

A function can therefore rely on it that nothing else changes the value behind its pointer. The compiler passes this to LLVM, which uses it to make programs faster.

## Optional pointers

`?` in front of a pointer type means that the value may be `None`. The compiler accepts its use only after a check:

```astry
struct Item { name str, count i32 }

fn find(items ^Item<>, name str) ?^Item from items {
    for i in 0..items^.len() {
        if items^.<i>.name == name { return &items^.<i> }
    }
    None
}

fn main() {
    let items = <Item { "sword", 1 }, Item { "arrow", 20 }>
    let found = find(&items, "arrow")
    if found != None {
        found^.count += 5
        println("{} {}", found^.count, found^.name)
    }
    if find(&items, "bow") == None { println("no bow") }
}
```

```terminal
$ astry run main.ay
25 arrow
no bow
```

Without the check, the program does not compile:

```astry
fn reset(count ?^i32) {
    count^ = 0              // error: `count` may be `None` here
}
```

- Inside `if found != None { }`, `found` is used like a `^Item`. `and`, `or`, `not`, and `while` work too.
- After `if found == None { return }`, the rest of the function can use it. `break` and `continue` have the same effect in a loop.
- A new value for `found` ends the effect of the check, unless the new value is known to exist.
- `if found { }` is an error, because `if` takes only a `bool`.
- A `^T` can be passed where a `?^T` is expected. The other way needs the check.
- The check works for variables, parameters, and their fields. Other values, such as the result of a call or an item of an array, go into a variable first.
- `?^const T` only reads, like `^const T`.
- All other rules for pointers apply without a change.

`?` also works for [function values](@/language/functions.md#functions-as-values).

## Returning a pointer

A returned pointer comes from a pointer parameter. The caller treats it as a pointer into the value that it passed.

```astry
fn longer(a ^const str, b ^const str) ^const str {
    if a^.len() > b^.len() { a } else { b }
}

fn main() {
    let x = "dragon"
    let y = "stone"
    let p = longer(&x, &y)
    println("{}", p^)
}
```

```terminal
$ astry run main.ay
dragon
```

With several pointer parameters, all of them stay in use while the result is used. `from` names the parameter that the result comes from, so the others are free earlier:

```astry
fn find(list ^const i32<>, key ^const i32) ^const i32 from list {
    for i in 0..list^.len() {
        if list^.<i> == key^ { return &list^.<i> }
    }
    &list^.<0>
}
```

The compiler checks that the function keeps to its `from`.
