+++
title = "Processes"
description = "Run a program, wait for a child, or exit the current process."
weight = 19
+++

Import `std/process` to start programs. Pass a `str<>` with the executable name first and one item per argument. The system looks up executable names on PATH. Arguments go directly to the program, so spaces stay inside an argument and shell expressions stay literal.

```astry
use std/process

fn main() {
    let code = process::run(<"echo", "Hello Astry">)
    println("Exit code {}", code)
}
```

```terminal
$ astry run main.ay
Hello Astry
Exit code 0
```

## Starting and waiting

`run(args)` starts a child and waits for it. For work that can overlap, call `spawn(args)` and keep the returned process ID. Wait once for every child you start to release its system resources.

```astry
use std/process

fn main() {
    let pid = process::spawn(<"sh", "-c", "exit 7">)
    if pid < 0 { return }
    println("Child exited with {}", process::wait(pid))
}
```

```terminal
$ astry run main.ay
Child exited with 7
```

- `spawn(args)` returns a positive `i32` PID or −1 on failure. An empty command, an empty executable name or a zero byte in any argument fails. Other arguments may be empty.
- `wait(pid)` accepts a positive child PID. It retries interrupted waits and returns −1 for invalid IDs or other wait errors.
- `run(args)` and `wait(pid)` return the child's exit code or 128 plus the signal number if a signal terminated it. These ranges overlap. A failed start or wait returns −1.

Children inherit the [environment](@/language/env.md), working directory and standard streams. To use shell syntax, pass a shell explicitly as in the second example. Keep untrusted inputs in separate arguments.

## Current process

`id()` returns the current process ID and `parent_id()` returns its parent's ID, both as `i32`. `exit(code)` terminates the current process through libc without returning through Astry scopes. Prefer returning from `main` when local cleanup should run.

The current implementation targets Linux with glibc. It uses the dynamic loader to access the environment and the Linux wait status format to decode child results.
