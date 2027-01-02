+++
title = "Ownership"
description = "Which part of a program frees a value, and when."
weight = 10
+++

Text, dynamic arrays, and types that contain them use memory on the heap. Each such value has exactly one owner. The memory is freed when the owner ends. There is no garbage collector, and the rules are checked while compiling.

Numbers, `bool`, `char`, and types that contain only these are copied.

## Handing on

An assignment, a `return`, and a `push` hand the value on to a new owner. The old name cannot be used afterwards.

```astry
let a = <1, 2, 3>
let b = a
b.push(4)
a.push(5)       // error: `a` was handed on, so it is gone here
```

`copy()` gives a second value, so both names stay usable:

```astry
let a = <1, 2, 3>
let b = a.copy()
a.push(4)
b.push(5)
```

For numbers, booleans and characters, `copy()` returns the value itself. This lets generic code copy an item in the same way for scalar and owned types.

A name that was handed on can get a new value and is usable again.

## Lending to a function

A function borrows its arguments. The caller still owns the value after the call. The form of the parameter shows what the function does with it:

| Parameter | The function can | The caller afterwards |
| --- | --- | --- |
| `v T<>` | Read the value | Has it |
| `v ^T<>` | Change the value | Has it, maybe changed |
| `v own T<>` | Keep, change, or free the value | No longer has it |

```astry
struct Team { names str<> }

fn show(names str<>) {
    for name in names { println("{name}") }
}

fn add(names ^str<>, name own str) {
    names^.push(name)
}

fn team(names own str<>) Team {
    Team { names }
}

fn main() {
    let names = <"Ann">
    add(&names, "Ben")
    show(names)
    let made = team(names)
    show(made.names)
}
```

```terminal
$ astry run main.ay
Ann
Ben
Ann
Ben
```

## What can be handed on

| Value | Rule |
| --- | --- |
| A variable or an `own` parameter | Allowed |
| A field, `p.names` | Allowed. `p` as a whole is usable again when the field has a new value |
| A name in a `match` pattern | Allowed, for that part of the value |
| An item, `v.<i>` | Error. `v.pop()` gives an item away, `v.<i>.copy()` copies it |
| The variable of a `for` | Error, the loop only lends it |
| A borrowed parameter | Error |

## End of a value

- A variable ends with its block, also when `return`, `break`, or `continue` leaves the block.
- The variables of a block end in reverse order.
- A variable that gets a new value frees its old value.
- A value that was handed on ends with its new owner.

A type can add its own step to the end of a value, see [drop](@/language/manual-memory.md#drop).
