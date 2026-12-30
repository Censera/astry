+++
title = "Environment and arguments"
description = "Read command-line arguments and manage the current process environment."
weight = 20
+++

## Command-line arguments

`env::args()` returns a fresh `str<>` containing the arguments after the program name. It preserves empty strings, spaces and argument order. Changing the array does not affect later calls.

```astry
use std/env

fn main() {
    for word in env::args() { println("[{}]", word) }
}
```

```terminal
$ astry run main.ay -- one two
[one]
[two]
```

`env::program()` returns the invocation name supplied by the caller as `argv[0]`, or an empty string if unavailable. It can be a relative path or an alias. It does not resolve the executable's location.

[Functions with a main argument](@/language/first-program.md) receive the same values as `env::args()` without needing an import. Reading invalid UTF-8 prints the argument index and exits with code 101. The invocation name has index 0 and is checked only by `env::program()`.

## Environment variables

An empty value is different from a missing variable.

```astry
use std/env

fn main() {
    if not env::set("ASTRY_EXAMPLE", "debug") { return }
    match env::get("ASTRY_EXAMPLE") {
        env::Result::ok(value) -> println(value),
        env::Result::missing -> println("missing")
    }
    _ = env::unset("ASTRY_EXAMPLE")
}
```

```terminal
$ astry run main.ay
debug
```

| Function | Result |
| --- | --- |
| `get(name)` | `Result::ok(str)` with an independent copy, or `Result::missing` if absent, invalid or unreadable as UTF-8 |
| `has(name)` | True if the name exists, even when the value is empty or contains invalid UTF-8 |
| `set(name, value)` | Creates or replaces a variable and returns whether it succeeded |
| `unset(name)` | Removes a variable and returns whether it succeeded. An already absent variable counts as success |

Names must be nonempty and cannot contain `=` or a zero byte. Values may contain `=` but cannot contain a zero byte. Invalid names give `false` from `has`, `set` and `unset`. Invalid values give `false` from `set`.

Changes affect the current process and [children started later](@/language/process.md). The parent shell and existing children keep their own environments. The environment is shared across threads. Avoid changing it while another thread might read or modify it.
