+++
title = "Structs and enums"
description = "Own types and their functions."
weight = 9
+++

## Structs

```astry
struct Point { x f64, y f64 }

fn main() {
    let a = Point { 3.0, 4.0 }
    let b = Point { x = 1.0, y = 2.0 }
    b.y = a.y
    println("{} {}", b.x, b.y)
}
```

```terminal
$ astry run main.ay
1.0 4.0
```

A value names all fields, or lists all values in order. The two forms do not mix.

## Functions of a type

`apply` adds functions to a type of the same file.

```astry
struct Counter { count i32 }

apply Counter {
    fn new() Counter { Counter { count = 0 } }

    fn add(self ^Counter, n i32) { self^.count += n }

    fn total(self Counter) i32 { self.count }
}

fn main() {
    let counter = Counter::new()
    counter.add(2)
    counter.add(3)
    println("{}", counter.total())
}
```

```terminal
$ astry run main.ay
5
```

| First parameter | The function | Call |
| --- | --- | --- |
| none | Belongs to the type | `Counter::new()` |
| `self Counter` | Reads the value | `counter.total()` |
| `self ^const Counter` | Reads the value through a pointer | `counter.total()` |
| `self ^Counter` | Can change the value | `counter.add(2)` |

## Enums

A value of an enum is one of its variants. A variant can hold values.

```astry
enum Shape {
    point,
    circle(f64),
    rect { w f64, h f64 }
}

fn area(shape Shape) f64 {
    match shape {
        Shape::point -> 0.0,
        Shape::circle(r) -> 3.14 * r * r,
        Shape::rect { w, h } -> w * h
    }
}

fn main() {
    println("{}", area(Shape::rect { w = 2.0, h = 1.5 }))
}
```

```terminal
$ astry run main.ay
3.0
```

- A pattern gives names to the values of a variant. `_` skips a value.
- A pattern for a variant with named fields lists every field, or `_` in its place.
- The names cannot change, and exist only in their arm.
- A `match` that misses a variant is an error.

## Visibility

A name without a modifier is visible only in its file. `pub` makes it visible to other files. Fields, variants, and functions in `apply` take the visibility of their type. `pri` limits a single one of them to its file.

[Modules](@/language/modules.md) shows how other files use a name.
