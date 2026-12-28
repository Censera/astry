+++
title = "Arrays and vectors"
description = "Lists with a fixed length and lists that grow."
weight = 8
+++

## Arrays

An array has a fixed length, which is part of its type.

```astry
let a i32[3] = [1, 2, 3]
let b = [1, 2, 3]
let zeros i32[8, 0]
b[0] = 9
let first = b[0]
```

- `i32[8, 0]` in a declaration creates 8 items that are all 0.
- `i32[3]` without a value has no items yet. The compiler makes sure that each one has a value before it is read.
- An index outside the array stops the program. A constant index outside is an error.

## Vectors

A vector is a list on the heap that can grow. Its brackets are `<` and `>`.

```astry
fn main() {
    let numbers i32<> = <1, 2, 3>
    numbers.push(4)
    numbers.<0> = 10
    let last = numbers.pop()
    println("{} {last} {}", numbers.<0>, numbers.len())
}
```

```terminal
$ astry run main.ay
10 4 3
```

| Form | Description |
| --- | --- |
| `T<>` | The type of a vector with items of type `T` |
| `<1, 2, 3>` | A vector with three items |
| `let v i32<8, 0>` | A vector with 8 items that are all 0 |
| `let v i32<100>` | An empty vector with room for 100 items |
| `v.<i>` | The item at position `i` |
| `v.push(x)` | Adds an item at the end |
| `v.pop()` | Takes the last item. Stops when the vector is empty |
| `v.len()` | The number of items, as `usize` |
| `v.copy()` | A second vector with its own items |

An index outside the vector stops the program, in debug and in release.

`>` ends an index. A comparison inside an index needs parentheses: `v.<(a > b)>`.

A vector has one owner and is freed automatically, see [Ownership](@/language/ownership.md).
