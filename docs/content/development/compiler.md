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

`astry check` builds no program. When there are no errors, it also looks for advice in `src/check/advice.ay`. For advice about speed, it generates the LLVM code of every function with a loop and discards it. `src/output/missed.ay` notes why a loop stays slow, and `src/command/speed.ay` writes the advice and the changed line. `src/common/advices.ay` lists the name and the reason of every advice.

## LLVM code

To see the generated code, write it to a file next to the program:

```sh
astry build main.ay --emit-llvm
```

This creates `main` and `main.ll`. `clang` compiles the LLVM file and links the executable with the required system libraries.

With `--release`, an `if` with two short integer calculations becomes code without a branch. The program calculates both sides, selects one, and stops only when the selected side does not fit. A calculation with one variable and constants, such as `n * 3 + 1`, then needs a single check of `n`. `src/output/branchless.ay` decides when this applies, and `src/output/reach.ay` finds the limits of the variable.

A `for` loop can also confirm its checks in advance. Before the first round, the program calculates whether a sum could overflow or an index could be outside an array. When neither is possible, it runs a version of the loop without these checks, which LLVM can process several items at a time. Otherwise it runs the version with all checks, so it stops at the same place with the same message. This applies to loops that contain only calculations, assignments, `if`, and calls of small functions, and no other loops. Calls of larger functions are allowed when the function takes and returns only numbers, `bool`, `char`, or structs of these, and they stay calls. The version without checks contains the body of each small function in place of its call, which also confirms the checks inside that function. A small function contains only calculations, assignments, `if`, and `return`. It can have a `require`, which is also confirmed in advance when its values are known before the loop. It can take and return structs that contain only numbers, `bool`, `char`, and other such structs, which includes operators such as `+` on these structs. Programs with `optimize = "size"` contain only the version with checks. `src/output/ahead.ay` contains this step, and `src/output/inline.ay` puts the functions into the loop.

Some checks depend on the items themselves, such as the overflow check in `a^.<i> = a^.<i> + b.<i>`. When nothing else in the loop can stop the program, the loop only remembers whether a result did not fit. The program stops directly after the loop, at the same place and with the same message, so LLVM can process several items at a time. This applies to `+`, `-`, and a `-` before a value for all integer types, and to `*` for integers with 8 or 16 bits when `cpu` is `"x86-64-v3"`, `"x86-64-v4"`, or `"x86-64-dynamic"`. With 2 to 8 such checks, the loop also remembers the round of the first one that failed. `src/output/late.ay` decides when this applies.

For a sum such as `sum += x`, the loop adds without a check and remembers how large the items can be. This size and the number of rounds then prove that no step was outside the type. Without this proof, the loop runs again from its start with all checks. This applies only to loops that write nothing except local variables.

Calculations with converted values often need no check. In `a as i64 * b as i64`, the result of two `i32` values always fits. `src/output/room.ay` finds these calculations.

In a `while` loop such as `while n != 1 { n = if n % 2 == 0 { n / 2 } else { n * 3 + 1 } }`, each round needs the result of the round before. The compiler calculates how far the variables can grow in 4 rounds. The program then checks once whether they are small enough, and runs 4 rounds without overflow checks. Otherwise it runs one round with all checks. `src/output/rounds.ay` finds the limits.

The limits that an `if` sets also count. In `if x < most { x + 1 }`, the calculation cannot overflow, and in `if x > n { x - n }`, it cannot overflow when `n` is not negative, which the program confirms once before the loop.

A loop that calls a lambda, such as `items^.<i> = step(items^.<i>)`, gets one version for each small lambda that `step` can hold. Before the first round, the program compares `step` with these lambdas once and runs the version that contains the body. The variables that the lambda uses become variables of that version. Any other lambda runs the version with the calls. When more than 4 small lambdas are possible, a function that receives a lambda written directly in the call gets a copy for that lambda instead.

A function that ends with a sum of calls to itself, such as `fibonacci(n - 1) + fibonacci(n - 2)`, runs its last call as a loop. This requires two proofs during compilation. First, when its signed parameters start at 0 or more, they stay there and every result is 0 or more. A parameter without this proof can have any value. Second, one integer parameter gets smaller with each round. At the call, the program checks that the signed parameters with the first proof are 0 or more, and otherwise runs the usual version. The loop adds the parts in a larger integer type and checks once at its end that the sum fits in the result type. No part is negative, so this check stops for the same sums, at the same place and with the same message. The function can contain only calculations, new variables, `if`, `return`, and calls to itself. `src/output/gathered.ay` contains the proofs.

Release builds also pass facts about dynamic arrays to LLVM. Writing an item never changes the address or the length of an array, so LLVM can keep both in registers. Two arrays never share their items, so writing to one array does not force the program to read the other one again. The second fact applies only to parameters and new local arrays that the function does not move, replace, or lend to code that can change them. `src/output/owners.ay` finds these arrays.

## Runtime

Every program includes `std/runtime.ay` for error and out-of-memory reporting. The Astry compiler generates the native `main` entry point for programs and tests. It initializes stack protection, passes the argument vector to `std/env` when present, and calls `astry_main`. On return, `std/io` flushes the native stdout stream before the optional leak check. Normal shutdown preserves the exit code. In checked programs, `std/debug` tracks memory from `alloc`.

The compiler embeds the runtime through `src/std.ay`. Rebuild the compiler after changing the embedded modules. Runtime functions are emitted in the program’s LLVM file. The compiler skips stack and memory instrumentation inside `std/runtime` so failures can be reported while the tracker is locked or the stack is low. Diagnostics flush stdout, write directly to stderr using fixed buffers and exit with status 101.

## Standard modules

The loader includes `std/io.ay` as `std/io` once per program. Its public names and the `io` qualifier are available in every user module. The compiler imports `std/fs` for file operations and `std/process` to launch programs. Both use ordinary module resolution. The compiler resolves format placeholders at direct print calls. The Astry functions in `io` handle the resulting text and line input through private external bindings. `print` and `println` use `fwrite`, which shares the output buffer of the C library, and all parts of one call are written together. Up to 256 bytes are collected on the stack first, so no memory is requested for them. Calls that follow each other in a block are joined into one write. A call joins when its values are names, fields, items, or calculations with them, because evaluating them cannot print or change anything. When such a calculation stops the program, the text of the calls before it is written first. A value with a width of up to 72 columns and a fill of one byte is built on the stack. The compiler decides this while compiling when the width is known, and otherwise the program decides it. All other values with a width, a precision, or a base are built in memory on the heap. The bindings `native_read` and `native_write` link to the C symbols `read` and `write`. The public `io::read` takes a descriptor and returns a `LineResult`. The public `io::write` takes a descriptor and a string and returns a `bool` indicating success.

The registry in `src/std.ay` includes each module from `std/` with `embed`. Only the compiler uses `embed`. It is not part of the language yet, and it can change in any version. Register new modules in its `source` function. Rebuilding the compiler picks up changes to registered files automatically. Only `std/io` puts names in scope automatically. The compiler also loads four modules for built-in operations.

- `std/mem.ay` checks allocation sizes and calls `realloc` and `free` for ordinary heap storage. A null starting pointer requests fresh storage. Zero-byte requests reserve one byte. The compiler places literal text one byte after an aligned address. `std/mem` uses the odd address to recognize literals, which copies can share and cleanup must skip. Owned text uses aligned heap storage. An array with no capacity grows to four items on its first push. Each later growth doubles capacity. A copy reserves only the current length and copies the occupied bytes. The compiler then copies any values owned by the elements. The embedded `std/debug` module tracks manual memory in checked builds. Import `std/mem` to use its public byte buffer functions.
- `std/text.ay` compares text, copies `str` and `String` values, joins text with `..` and appends it with `String.push()`. It also implements `.bytes()` and `.to_c()` and finds the terminator for `str::from_c()`.
- `std/utf8.ay` validates UTF-8, encodes characters and implements `.chars()` and `String.pop()`. An explicit `use std/utf8` makes `utf8::is_utf8` available.
- `std/fmt.ay` formats integers and floating-point numbers for `.to_str()`, interpolation, printing and `String.push()`.

The compiler embeds `std/stack.ay` in every program. On Linux x86-64 with glibc, it reads the current thread’s stack bounds and reserves up to 256 KiB for handling failures. The compiler emits the thread-local limit and a 64 KiB alternate signal stack. Startup installs the overflow handler only when the stack limit is finite and the process still has the default segmentation fault handler. The handler writes the overflow diagnostic and exits with status 101 for faults near the bottom of the stack. Other faults restore the default handler.

The compiler skips stack and memory instrumentation inside the embedded stack module so initialization and signal handling cannot recursively call the checks they support. Checked callbacks from C initialize the current thread’s limit before entering user code.

When memory checks are enabled, the loader adds the embedded `std/debug.ay` for the tracker. This unit also skips memory-tracking calls. A local `debug.ay` still gets normal checks. The tracker keeps stack, arithmetic and ordinary array bounds checks. The two allocator calls inside `std/mem` skip the C write hook so the tracker can allocate and release its own storage.

The exemption is local to the code being compiled. Other functions retain their own checks, so helpers called while holding the tracking lock must also avoid calling the tracker.

The compiler calls the tracking entry points directly. These are private Astry functions in `std/debug`. Each operation takes the tracker lock before accessing shared records. On Linux x86-64 with glibc, `std/debug` stores the default mutex in five zero-initialized `u64` words. This matches the 40-byte size, 8-byte alignment and initial state of `PTHREAD_MUTEX_INITIALIZER`. Only locking and unlocking call pthreads. The compiler generates shutdown code that flushes output and then calls `std/debug::leaks` directly in checked programs and tests.

Only the embedded tracker can access the private virtual memory helpers in `std/mem` from another module. On Linux x86-64, `reserve` uses `mmap` to reserve an inaccessible region, starting at 16 TiB and halving the request down to 1 GiB. The tracker starts allocations one quarter of the way into that region. The `enable` helper uses `mprotect` to make memory readable and writable in 1 MiB steps. The `pages` helper uses `madvise` to discard only complete 16 KiB ranges, preserving adjacent live data. The native declarations use pointer-sized integer addresses so the tracker can work with addresses without triggering pointer checks while holding its lock.

Astry checks sizes, aligns blocks, preserves data on resize and rejects operations that would lose an owned value. Pointers outside the tracked region use the ordinary allocator.

The tracker stores allocations in address order, caches the last lookup and compacts dead records. A resize looks up the old block again after allocation because growing the records can move them. A ring keeps the most recent 16,384 frees and moves for diagnostics. Compaction asks `std/mem` to discard unused pages.

The same module checks pointer movement, reads, writes, fills, C string scans and pointer distances. Astry checks the available space before multiplying an index or count by the element size. On failure, `std/debug` writes the message and optional related location into a fixed stack buffer. It borrows string literals and writes decimal digits directly so that string cleanup cannot reenter the tracker while the lock is held. The shared `std/runtime::stop` function prints the diagnostic with the current location and exits with status 101.

Each tracked byte has one initialization bit and one ownership bit. The ownership bitmap is allocated on the first owning write. Resizing copies only the retained bits, so growing a block leaves the new bytes uninitialized.

The loader maps `use std/math` to the embedded copy of `std/math.ay`. Imports outside `std/` resolve relative to the main file.

The compiler reads `TMPDIR`, `TERM` and `NO_COLOR` through `std/env`. During bootstrap, Astry 0.1.2 uses the read-only adapter in `src/std/env.ay` because its runtime predates the argument handoff.

For `main(args str<>)`, the compiler includes `std/env` and calls `env::args()` before entering main. This does not introduce names into user scope. At startup, `std/env` stores the argument count and a read-only pointer to the original vector. The private `word` function returns a pointer to one argument or null past the end. Only requested strings are copied and checked for UTF-8. Test builds call `std/env::chosen` to parse the decimal test index directly from the first argument. A missing index or an overflow returns `u64::max`, which takes the unknown-test branch.

The compiler uses `std/time` for build and test timings. Astry 0.1.2 resolves that import through the symbolic link at `src/std/time.ay`. Keep the link pointing to `std/time.ay` so the bootstrap compiler and the embedded module use the same source.

Astry 0.1.2 loads `src/std/fs.ay` during the first bootstrap build. This adapter uses the file functions supplied by that release. Later builds use the embedded `std/fs.ay` module.

During that first build, Astry 0.1.2 also loads `src/std/process.ay` for `process::id()` and supplies its own `run`. Subsequent builds resolve `run` through the explicit `use std/process` import.
