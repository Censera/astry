+++
title = "Modules"
description = "Splitting a program into files."
weight = 14
+++

Each file is a module. Astry looks for `use shapes/circle` in `shapes/circle.ay` relative to the folder of the main file.

The `std/` prefix is reserved for modules bundled with the compiler. For example, [`use std/math`](@/language/math.md) imports the standard math module, while `use math` imports a local `math.ay`. [`use std/time`](@/language/time.md) provides clocks and sleep. A missing standard module is an error even if a project has a file with that path.

Import `std/thread` to run a function or a kept lambda on a new thread.

```astry
use std/thread

fn work() {
    println("Hello from a worker")
}

fn main() {
    let worker = thread::spawn(work)
    if not worker.started() {
        println("Could not start the worker")
        return
    }
    if not thread::join(worker) {
        println("Could not join the worker")
    }
}
```

- `thread::spawn` takes ownership of a function with type `fn()`. The worker can start before `spawn` returns.
- `thread::join(worker)` waits for completion. `thread::detach(worker)` lets the worker continue independently. Both consume the handle and return `true` on success.
- Dropping an active handle detaches it. Process exit can stop detached workers before they finish. Join workers whose results or cleanup matter.
- `thread::current()` returns an opaque pthread handle as a `usize`. It can be reused after the thread exits.
- `thread::bounds(&base, &size)` returns `true` when it obtains the current stack’s base address and size in bytes. Both output variables must be `usize`. Read them only on success.

Use `std/thread` for a non-recursive mutex. Initialize each mutex with `let mutex = thread::MUTEX`. Keep it at a stable address and pass `&mutex` to `thread::lock` and `thread::unlock`. Both return `true` on success. Only the thread that acquired the lock may release it. Never copy a mutex once it has been used.

Every module gets the public names of [`std/io`](@/language/functions.md#standard-io) automatically. Both `println("Hello")` and `io::println("Hello")` work without a `use` line. Local declarations and explicit imports take priority over implicit names. If you import a local `io.ay`, use `use std/io as console` to refer to the standard module as `console::`.

```astry
use { std/io as console, std/math }

fn main() {
    console::println("{}", math::lcm(24, 40))
}
```

```terminal
$ astry run main.ay
120
```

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
