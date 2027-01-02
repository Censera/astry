+++
title = "Standard modules"
description = "The modules in std, what each one does, and what it requires."
weight = 5
+++

The standard library and the runtime are written in Astry. Their files are in `std`, and the compiler contains a copy of them.

| Module | Responsibility | Availability | Requires |
| --- | --- | --- | --- |
| `std/io` | Input and output | In every module, without `use` | C library |
| `std/collections` | Dynamic array methods, Deque, Map, Set and Heap | Built-in operations, `use` | None |
| `std/sort` | Sorting and reversing arrays | Built-in operations, `use` | None |
| `std/numbers` | Numeric methods | Built-in operations | None |
| `std/json` | JSON parsing and serialization | `use` | None |
| `std/path` | Path manipulation | `use` | None |
| `std/thread` | Threads, stack bounds and mutexes | Internal, `use` | Linux, glibc |
| `std/env` | Arguments and environment variables | `use` | C library |
| `std/fs` | Files and folders | `use` | C library, POSIX |
| `std/process` | Starting other programs | `use` | Linux, glibc |
| `std/random` | Random numbers | `use` | Linux, glibc |
| `std/time` | Clocks and sleep | `use` | Linux |
| `std/math` | Mathematical functions | `use` | C library |
| `std/mem` | Memory of texts and dynamic arrays, and functions for byte arrays | Built-in operations, `use` | C library, Linux for the tracker |
| `std/utf8` | Checking and converting UTF-8 | Built-in operations, `use` | None |
| `std/text` | Comparing, copying, and joining text | Built-in operations | None |
| `std/fmt` | Converting numbers to text | Built-in operations | None |
| `std/runtime` | Error messages | In every program, internal | C library |
| `std/stack` | Stack protection | In every program, internal | Linux, glibc |
| `std/debug` | Memory checks | In programs with memory checks, internal | Linux, glibc |

The compiler calls the modules for built-in operations by itself, such as `std/text` for `..`.

## How modules are embedded and found

`src/std.ay` includes each file of `std/` in the compiler with `embed`. Only the compiler uses `embed`. It is not part of the language yet, and it can change in any version.

- To add a module, register it in the function `source` in `src/std.ay`.
- After a change in `std/`, rebuild the compiler.

`use` with a path that begins with `std/` finds the embedded file. All other paths are relative to the main file.

## Printing

The compiler resolves the placeholders of a format at direct print calls. `print` and `println` use `fwrite`, which shares the output buffer of the C library. All parts of one call are written together. Up to 256 bytes are collected on the stack first, so no memory is requested for them.

**Joined calls.** Calls that follow each other in a block are joined into one write. A call joins when its values are names, fields, items, or calculations with them, because evaluating them cannot print or change anything. When such a calculation stops the program, the text of the calls before it is written first.

**Widths.** A value with a width of up to 72 columns and a fill of one byte is built on the stack. The compiler decides this while compiling when the width is known, and otherwise the program decides it. All other values with a width, a precision, or a base are built in memory on the heap.

**Descriptors.** `io::read` takes a descriptor and returns a `LineResult`. `io::write` takes a descriptor and a string, and returns whether it succeeded. They call the C functions `read` and `write`.

## Texts and dynamic arrays

`std/mem` checks sizes and calls `realloc` and `free`. A request for 0 bytes reserves one byte.

- **Literal texts:** the compiler places them one byte after an aligned address. `std/mem` recognizes the odd address, so copies can share the text, and nothing releases it. Owned text uses aligned memory.
- **Growth:** an array without capacity grows to four items with its first `push`. Each later growth doubles the capacity.
- **Copies:** a copy reserves only the current length and copies these bytes. The compiler then copies the values that the items own.

## Text operations

| Module | Operations |
| --- | --- |
| `std/text` | Comparing text, copies of `str` and `String`, `..`, `String.push()`, `.bytes()`, `.to_c()`, and the end of the text for `str::from_c()` |
| `std/utf8` | Checking UTF-8, encoding characters, `.chars()`, and `String.pop()` |
| `std/fmt` | Integers and floats in `.to_str()`, in `{ }` inside a text, in printing, and in `String.push()` |

## Built-in methods

- `std/numbers.ay` provides built-in numeric methods through concrete `apply` blocks. All integer and float types share the generic clamp implementation.
- `std/text.ay` compares text, copies `str` and `String` values, joins text with `..` and appends it with `String.push()`. It also implements `.bytes()` and `.to_c()` and finds the terminator for `str::from_c()`. Its built-in `apply str` block provides text methods for both `str` and borrowed views of `String`. The concrete `apply str<>` block provides `join` for arrays of finished text.
- `std/utf8.ay` validates UTF-8, encodes characters and implements `.chars()` and `String.pop()`. The built-in `apply u8<>` block exposes `is_utf8()` and `to_str()`. The encoder uses `char.len()` to determine how many bytes to write. The `apply char` blocks in `std/utf8` and `std/text` share one method namespace. Letter, decimal digit and case checks use ASCII comparisons and a binary search over Unicode category boundaries. Regenerate the table with `python3 tools/unicode_categories.py` using Python with Unicode 16.0.0 data. The low four bits of each entry flag decimal digits, letters, uppercase and lowercase, respectively. The remaining bits hold the first code point of the range.
