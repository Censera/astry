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

`apply` adds functions to a struct or an enum.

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

### In several files

A type can have any number of `apply` blocks, also in other files of the project. This program adds `sum` to a type of `point.ay`:

```astry
// point.ay
pub struct Point { x i32, y i32 }
```

```astry
use point

apply Point {
    fn sum(self Point) i32 { self.x + self.y }
}

fn main() {
    let point = Point { 1, 2 }
    println("{}", point.sum())
}
```

```terminal
$ astry run main.ay
3
```

- The functions exist in the whole program, as soon as one file of it uses the file with the `apply` block.
- An `apply` block in another file cannot use private fields and functions of the type.
- Two functions of a type cannot have the same name, also in different files.
- [Operators](@/language/operators.md#operators-for-a-type) are written in `apply` blocks too.
- `drop` and `copy` must be in the file that declares the type, because they change what happens to every value of it.

## Enums

A value of an enum is one of its variants. A variant can hold values.

```astry
enum Shape {
    Point,
    Circle(f64),
    Rect { w f64, h f64 }
}

fn area(shape Shape) f64 {
    match shape {
        Shape::Point -> 0.0,
        Shape::Circle(r) -> 3.14 * r * r,
        Shape::Rect { w, h } -> w * h
    }
}

fn main() {
    println("{}", area(Shape::Rect { w = 2.0, h = 1.5 }))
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
- The name of a variant begins with a capital letter. `None` can be one too: `Shape::None` is a variant, and `None` alone is the [empty pointer](@/language/pointers.md).

## Visibility

A name without a modifier is visible only in its file. `pub` makes it visible to other files. Fields, variants, and functions in `apply` take the visibility of their type. `pri` limits a single one of them to its file.

[Modules](@/language/modules.md) shows how other files use a name.
