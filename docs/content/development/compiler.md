+++
title = "How the compiler works"
description = "The way from a source file to a program."
weight = 1
+++

The compiler goes through these steps in order. LLVM code is only generated when no step before it finds an error.

| Step | Source | Result |
| --- | --- | --- |
| Read | `src/syntax/load.ay` | The main file, and the files of all modules that `use` names |
| Lex | `src/syntax/lexer.ay` | Words, numbers, texts, and symbols |
| Parse | `src/syntax/parser.ay` `src/syntax/items.ay` | The syntax tree |
| Collect | `src/check/declarations.ay` | The functions, types, and globals of all modules |
| Resolve | `src/check/names.ay` | What each name refers to |
| Check types | `src/check/check.ay` | A tree in which every expression has a type |
| Check values | `src/check/initialized.ay` | Whether each variable has a value before it is read |
| Check owners | `src/check/owned.ay` `src/check/loans.ay` | Where values move, end, and are borrowed |
| Generate | `src/output/generate.ay` | LLVM code as text |
| Link | `src/build.ay` | The program |

`astry check` stops before the LLVM code is generated. When there are no errors, it also looks for advice in `src/check/advice.ay`.

## LLVM code

To see the generated code, write it to a file next to the program:

```sh
astry build main.ay --emit-llvm
```

This creates `main` and `main.ll`. `clang` compiles the LLVM file and links the executable with the required system libraries.

## Runtime

Every program includes `std/runtime.ay` for error and out-of-memory reporting. The Astry compiler generates the native `main` entry point for programs and tests. It initializes stack protection, passes the argument vector to `std/env` when present, and calls `astry_main`. On return, `std/io` flushes the native stdout stream before the optional leak check. Normal shutdown preserves the exit code. In checked programs, `std/debug` tracks memory from `alloc`.

The compiler embeds the runtime through `src/std.ay`. Rebuild the compiler after changing the embedded modules. Runtime functions are emitted in the program’s LLVM file. The compiler skips stack and memory instrumentation inside `std/runtime` so failures can be reported while the tracker is locked or the stack is low. Diagnostics flush stdout, write directly to stderr using fixed buffers and exit with status 101.

## Standard modules

The loader includes `std/io.ay` as `std/io` once per program. Its public names and the `io` qualifier are available in every user module. The compiler imports `std/fs` for file operations and `std/process` to launch programs. Both use ordinary module resolution. The compiler resolves format placeholders at direct print calls. The Astry functions in `io` handle the resulting text and line input through private external bindings. `print` and `println` use `fwrite`, which shares the output buffer of the C library, and the compiler passes each part of a formatted text to it without joining the parts first. The bindings `native_read` and `native_write` link to the C symbols `read` and `write`. The public `io::read` takes a descriptor and returns a `LineResult`. The public `io::write` takes a descriptor and a string and returns a `bool` indicating success.

The registry in `src/std.ay` includes each module from `std/` with `embed`. Only the compiler uses `embed`. It is not part of the language yet, and it can change in any version. Register new modules in its `source` function. Rebuilding the compiler picks up changes to registered files automatically. Only `std/io` puts names in scope automatically. The loader includes `std/sort.ay` and `std/collections.ay` so their `apply T<>` methods are available without an import. The compiler specializes each array method independently for the element type of the receiver. The compiler loads four modules for built-in operations.

- `std/mem.ay` checks allocation sizes and calls `realloc` and `free` for ordinary heap storage. A null starting pointer requests fresh storage. Zero-byte requests reserve one byte. The compiler places literal text one byte after an aligned address. `std/mem` uses the odd address to recognize literals, which copies can share and cleanup must skip. Owned text uses aligned heap storage. An array with no capacity grows to four items on its first push. Each later growth doubles capacity. A copy reserves only the current length and copies the occupied bytes. The compiler then copies any values owned by the elements. The embedded `std/debug` module tracks manual memory in checked builds. Import `std/mem` to use its public byte buffer functions.
- `std/numbers.ay` provides built-in numeric methods through concrete `apply` blocks. All integer and float types share the generic clamp implementation.
- `std/text.ay` compares text, copies `str` and `String` values, joins text with `..` and appends it with `String.push()`. It also implements `.bytes()` and `.to_c()` and finds the terminator for `str::from_c()`. Its built-in `apply str` block provides text methods for both `str` and borrowed views of `String`. The concrete `apply str<>` block provides `join` for arrays of finished text.
- `std/utf8.ay` validates UTF-8, encodes characters and implements `.chars()` and `String.pop()`. The built-in `apply u8<>` block exposes `is_utf8()` and `to_str()`. The encoder uses `char.len()` to determine how many bytes to write. The `apply char` blocks in `std/utf8` and `std/text` share one method namespace. Letter, decimal digit and case checks use ASCII comparisons and a binary search over Unicode category boundaries. Regenerate the table with `python3 tools/unicode_categories.py` using Python with Unicode 16.0.0 data. The low four bits of each entry flag decimal digits, letters, uppercase and lowercase, respectively. The remaining bits hold the first code point of the range.
- `std/fmt.ay` formats integers and floating-point numbers for `.to_str()`, interpolation, printing and `String.push()`.

The compiler embeds `std/stack.ay` in every program. On Linux x86-64 with glibc, it calls `thread::bounds` from `std/thread` to read the current thread’s stack bounds and reserves up to 256 KiB for handling failures. The compiler emits the thread-local limit and a 64 KiB alternate signal stack. Startup installs the overflow handler only when the stack limit is finite and the process still has the default segmentation fault handler. The handler writes the overflow diagnostic and exits with status 101 for faults near the bottom of the stack. Other faults restore the default handler.

The compiler skips stack and memory instrumentation inside `std/stack` and `std/thread` so initialization and signal handling cannot recursively call the checks they support. Checked callbacks from C initialize the current thread’s limit before entering user code.

When memory checks are enabled, the loader adds the embedded `std/debug.ay` for the tracker. This unit also skips memory-tracking calls. A local `debug.ay` still gets normal checks. The tracker keeps stack, arithmetic and ordinary array bounds checks. The two allocator calls inside `std/mem` skip the C write hook so the tracker can allocate and release its own storage.

The exemption is local to the code being compiled. Other functions retain their own checks, so helpers called while holding the tracking lock must also avoid calling the tracker.

The compiler calls the tracking entry points directly. These are private Astry functions in `std/debug`. Each operation takes the tracker lock before accessing shared records. On Linux x86-64 with glibc, `std/thread` stores the default mutex in five zero-initialized `u64` words. This matches the 40-byte size, 8-byte alignment and initial state of `PTHREAD_MUTEX_INITIALIZER`. Only locking and unlocking call pthreads. The compiler generates shutdown code that flushes output and then calls `std/debug::leaks` directly in checked programs and tests.

Only the embedded tracker can access the private virtual memory helpers in `std/mem` from another module. On Linux x86-64, `reserve` uses `mmap` to reserve an inaccessible region, starting at 16 TiB and halving the request down to 1 GiB. The tracker starts allocations one quarter of the way into that region. The `enable` helper uses `mprotect` to make memory readable and writable in 1 MiB steps. The `pages` helper uses `madvise` to discard only complete 16 KiB ranges, preserving adjacent live data. The native declarations use pointer-sized integer addresses so the tracker can work with addresses without triggering pointer checks while holding its lock.

Astry checks sizes, aligns blocks, preserves data on resize and rejects operations that would lose an owned value. Pointers outside the tracked region use the ordinary allocator.

The tracker stores allocations in address order, caches the last lookup and compacts dead records. A resize looks up the old block again after allocation because growing the records can move them. A ring keeps the most recent 16,384 frees and moves for diagnostics. Compaction asks `std/mem` to discard unused pages.

The same module checks pointer movement, reads, writes, fills, C string scans and pointer distances. Astry checks the available space before multiplying an index or count by the element size. On failure, `std/debug` writes the message and optional related location into a fixed stack buffer. It borrows string literals and writes decimal digits directly so that string cleanup cannot reenter the tracker while the lock is held. The shared `std/runtime::stop` function prints the diagnostic with the current location and exits with status 101.

Each tracked byte has one initialization bit and one ownership bit. The ownership bitmap is allocated on the first owning write. Resizing copies only the retained bits, so growing a block leaves the new bytes uninitialized.

The loader maps `use std/math` to the embedded copy of `std/math.ay`. Imports outside `std/` resolve relative to the main file.

The compiler reads `TMPDIR`, `TERM` and `NO_COLOR` through `std/env`.

For `main(args str<>)`, the compiler includes `std/env` and calls `env::args()` before entering main. This does not introduce names into user scope. At startup, `std/env` stores the argument count and a read-only pointer to the original vector. The private `word` function returns a pointer to one argument or null past the end. Only requested strings are copied and checked for UTF-8. Test builds call `std/env::chosen` to parse the decimal test index directly from the first argument. A missing index or an overflow returns `u64::max`, which takes the unknown-test branch.

The compiler uses `std/time` for build and test timings. It uses `std/fs` for files and `std/process` to start and wait for child processes.
