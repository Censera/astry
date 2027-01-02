+++
title = "Files and directories"
description = "Read and write whole files or open descriptors for use with std/io."
weight = 18
+++

Import `std/fs` to work with files and directories. Use [std/path](@/language/path.md) to join paths or inspect file names. Relative paths start at the process's working directory. Empty paths and paths containing a zero byte fail.

## Whole files

```astry
use std/fs

fn main() {
    if not fs::write("notes.txt", "Hello") {
        return
    }
    if not fs::append("notes.txt", " Astry") {
        return
    }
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

## Copying and inspecting files

`copy(source, target)` copies a regular file in chunks and returns a `bool`. It creates the target or replaces its contents. The parent directory must already exist. Copying a file onto itself fails, even through a hard link or symbolic link. The copy preserves bytes only. A failed write can leave a partial file.

`size(path)` returns a regular file's byte count as an `i64`. An empty file has size zero. A directory, a missing path or a failed lookup gives `-1`. Size and type checks follow symbolic links.

```astry
use std/fs

fn main() {
    if not fs::mkdir_all("build/data") {
        return
    }
    if not fs::write("build/data/original", "café") {
        return
    }
    if fs::copy("build/data/original", "build/data/backup") {
        println("{} bytes", fs::size("build/data/backup"))
    }
}
```

```terminal
$ astry run main.ay
5 bytes
```

## File descriptors

`fs::open(path, mode)` returns an `i32` descriptor or a negative value on failure. Choose one mode. `fs::READ` opens an existing file, `fs::WRITE` creates or truncates, and `fs::APPEND` creates or writes at the end. Close each successful open exactly once with `fs::close(fd)`.

```astry
use std/fs

fn main() {
    let fd = fs::open("events.txt", fs::APPEND)
    if fd < 0 {
        return
    }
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
| `is_file(path)` | Returns true for a regular file |
| `is_dir(path)` | Returns true for a directory |
| `list(path)` | Returns `ListResult::ok(names)` or `ListResult::failed` |
| `remove(path)` | Unlinks a file or symbolic link |
| `rename(source, target)` | Renames or moves a path. May replace an existing target |
| `mkdir(path)` | Creates one directory. Its parent must exist |
| `mkdir_all(path)` | Creates missing directories along the path. Succeeds if the directory already exists |
| `rmdir(path)` | Removes an empty directory |
| `cwd()` | Returns the current working directory as a string, or an empty string if the system call fails |

The modifying operations return a `bool`. Directory creation respects the process umask. The working directory must be valid UTF-8 and fit in 4096 bytes including the terminating zero.

## Listing a directory

`list` returns the immediate entry names as a `str<>` in filesystem order. It includes hidden names and skips `.` and `..`. An empty directory gives an empty array. A read error or a name containing invalid UTF-8 fails the whole listing.

Use `path::join` to inspect each entry relative to its directory.

```astry
use std/fs { ListResult }
use std/path { join }

fn main() {
    if not fs::mkdir_all("notes/drafts") {
        return
    }
    if not fs::write("notes/today.txt", "Hello") {
        return
    }
    match fs::list("notes") {
        ListResult::ok(names) -> {
            for name in names {
                if fs::is_file(join("notes", name)) {
                    println(name)
                }
            }
        },
        ListResult::failed -> println("Cannot list notes")
    }
}
```

```terminal
$ astry run main.ay
today.txt
```
