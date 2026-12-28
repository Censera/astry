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

`runtime/astry.c` is the C code that is part of every program. It prints, grows dynamic arrays and texts, reads and writes files, and stops the program with a message when a check fails. In debug programs, it also contains the checks for memory from `alloc`.

The compiler contains a copy of this file in `src/runtime.ay`. After a change to the C file, update the copy:

```sh
python3 -I runtime/embed.py
```

## Built-in functions

Functions such as `println` are declared in `PRELUDE` in `src/syntax/load.ay`. The checker reads these lines like a normal module. The code of the functions is in the runtime, with `astry_rt_` before the name.
