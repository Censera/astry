+++
title = "Files and directories"
description = "Read and write whole files or open descriptors for use with std/io."
weight = 19
+++

Import `std/fs` to work with files and directories. Relative paths start at the process's working directory. Empty paths and paths containing a zero byte fail.

## Whole files

```astry
use std/fs

fn main() {
    if not fs::write("notes.txt", "Hello") { return }
    if not fs::append("notes.txt", " Astry") { return }
    match fs::read("notes.txt") {
        fs::ReadResult::ok(bytes) -> println(str::from(bytes)),
        fs::ReadResult::failed -> println("Cannot read notes.txt")
    }
}
```

```terminal
$ astry run main.ay
Hello Astry
```

| Function | Behavior |
| --- | --- |
| `read(path)` | Reads through EOF and returns `ReadResult::ok(bytes)` or `ReadResult::failed` |
| `write(path, text)` | Creates or truncates a file and writes a `str` |
| `write_bytes(path, bytes)` | Creates or truncates a file and writes a `u8<>` |
| `append(path, text)` | Appends a `str`, creating the file if needed |

These functions close their descriptors. Empty files return an empty byte array. Keep binary data as bytes. Only use `str::from` when the bytes are valid UTF-8.

Writes return a `bool`. A failed write may have already truncated or changed the file. No newline is added.

## File descriptors

`fs::open(path, mode)` returns an `i32` descriptor or a negative value on failure. Choose one mode. `fs::READ` opens an existing file, `fs::WRITE` creates or truncates, and `fs::APPEND` creates or writes at the end. Close each successful open exactly once with `fs::close(fd)`.

```astry
use std/fs

fn main() {
    let fd = fs::open("events.txt", fs::APPEND)
    if fd < 0 { return }
    let written = io::write(fd, "Started\n")
    let closed = fs::close(fd)
    println("{}", written and closed)
}
```

```terminal
$ astry run main.ay
true
```

Use [`std/io`](@/language/functions.md#standard-io) for line reads, raw bytes and text writes. The descriptor stays open across calls.

## Paths and directories

| Function | Behavior |
| --- | --- |
| `exists(path)` | Returns true if the path is accessible to the existence check |
| `remove(path)` | Unlinks a file or symbolic link |
| `rename(source, target)` | Renames or moves a path. May replace an existing target |
| `mkdir(path)` | Creates one directory. Its parent must exist |
| `rmdir(path)` | Removes an empty directory |
| `cwd()` | Returns the current working directory as a string, or an empty string if the system call fails |

The modifying operations return a `bool`. Directory creation respects the process umask. The working directory must be valid UTF-8 and fit in 4096 bytes including the terminating zero.
