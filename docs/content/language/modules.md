+++
title = "Modules"
description = "Splitting a program into files."
weight = 14
+++

Each file is a module. Its name is its path, seen from the folder of the main file.

```text
main.ay
shapes/
  circle.ay       shapes/circle
```

`use` brings names from another file:

```astry
// shapes/circle.ay
pub fn area(r f64) f64 { 3.14 * r * r }

pub fn is_large(r f64) bool { area(r) > 100.0 }
```

```astry
use shapes/circle { area }

fn main() {
    println("{} {}", area(2.0), circle::is_large(2.0))
}
```

```terminal
$ astry run main.ay
12.56 false
```

| Form | Description |
| --- | --- |
| `use a/b` | Brings all `pub` names of `a/b.ay` |
| `use a/b { x, y }` | Brings only `x` and `y` |
| `use a/b as c` | Gives the module another name |
| `use { a/b, c/d { x } }` | Several files together |
| `b::x` | The name `x` of the module `b` |
| `self::x` | The name `x` of this file |

- `use` lines stand at the start of the file.
- Upper and lower case in a path must match the file.
- Only `pub` names are visible in other files, see [Visibility](@/language/structs-and-enums.md#visibility).
- Two files cannot use each other, also not through a third file.
- A file can state its own name in the first line: `mod shapes/circle`. The name must match the path.

External packages are not supported yet.
