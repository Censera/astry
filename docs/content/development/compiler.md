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

This creates `main` and `main.ll`. `clang` translates the LLVM code and `runtime/astry.c` to machine code, and links them.

## Runtime

`runtime/astry.c` is the C code that is part of every program. It starts the program, keeps the original argument vector, and reports failed checks. In debug programs, it also contains the checks for memory from `alloc`.

The compiler contains a copy of this file in `src/runtime.ay`. After a change to the C file, update the copy:

```sh
python3 -I runtime/embed.py
```

## Standard modules

The loader includes `std/io.ay` as `std/io` once per program. Its public names and the `io` qualifier are available in every user module. The compiler imports `std/fs` for file operations and `std/process` to launch programs. Both use ordinary module resolution. The compiler resolves format placeholders at direct print calls. The Astry functions in `io` handle the resulting text and line input through two private external bindings, `native_read` and `native_write`. They link to the C symbols `read` and `write`. The public `io::read` takes a descriptor and returns a `LineResult`. The public `io::write` takes a descriptor and a string and returns a `bool` indicating success.

The same embedding command copies the modules under `std/` into `src/std.ay`. Run it after adding or changing a standard module, then rebuild the compiler. Only `std/io` puts names in scope automatically. The compiler also loads four modules for built-in operations.

- `std/mem.ay` checks allocation sizes and calls `realloc` and `free` for ordinary heap storage. A null starting pointer requests fresh storage. Zero-byte requests reserve one byte. The compiler places literal text one byte after an aligned address. `std/mem` uses the odd address to recognize literals, which copies can share and cleanup must skip. Owned text uses aligned heap storage. An array with no capacity grows to four items on its first push. Each later growth doubles capacity. A copy reserves only the current length and copies the occupied bytes. The compiler then copies any values owned by the elements. Debug tracking of manual memory and emergency out-of-memory reporting remain in C. Import `std/mem` to use its public byte buffer functions.
- `std/text.ay` compares text, copies `str` and `String` values, joins text with `..` and appends it with `String.push()`. It also implements `.bytes()` and `.to_c()` and finds the terminator for `str::from_c()`.
- `std/utf8.ay` validates UTF-8, encodes characters and implements `.chars()` and `String.pop()`. An explicit `use std/utf8` makes `utf8::is_utf8` available.
- `std/fmt.ay` formats integers and floating-point numbers for `.to_str()`, interpolation, printing and `String.push()`.

The loader maps `use std/math` to the embedded copy of `std/math.ay`. Imports outside `std/` resolve relative to the main file.

The compiler reads `TMPDIR`, `TERM` and `NO_COLOR` through `std/env`. During bootstrap, Astry 0.1.2 uses the read-only adapter in `src/std/env.ay` because its runtime lacks the argument accessor.

For `main(args str<>)`, the compiler includes `std/env` and calls `env::args()` before entering main. This does not introduce names into user scope. The native accessor `astry_rt_argument` returns a pointer to one argument or null past the end. Astry handles copying, UTF-8 validation and array construction.

The compiler uses `std/time` for build and test timings. Astry 0.1.2 resolves that import through the symbolic link at `src/std/time.ay`. Keep the link pointing to `std/time.ay` so the bootstrap compiler and the embedded module use the same source.

Astry 0.1.2 loads `src/std/fs.ay` during the first bootstrap build. This adapter uses the file functions supplied by that release. Later builds use the embedded `std/fs.ay` module.

During that first build, Astry 0.1.2 also loads `src/std/process.ay` for `process::id()` and supplies its own `run`. Subsequent builds resolve `run` through the explicit `use std/process` import.
