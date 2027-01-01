+++
title = "How the compiler works"
description = "The steps from a source file to a program."
weight = 1
+++

The steps run in this order. LLVM code is only generated when no step before it finds an error.

| Step | Source | Result |
| --- | --- | --- |
| Read | `src/syntax/load.ay` | The main file, and the files of all modules that `use` names |
| Lex | `src/syntax/lexer.ay` | Words, numbers, texts, and symbols |
| Parse | `src/syntax/parser.ay` `src/syntax/items.ay` | The syntax tree |
| Collect | `src/check/declarations.ay` | The functions, types, and globals of all modules |
| Resolve | `src/check/names.ay` | What each name refers to |
| Types | `src/check/check.ay` | A tree in which every expression has a type |
| Values | `src/check/initialized.ay` | Whether each variable has a value before it is read |
| Ownership | `src/check/owned.ay` `src/check/loans.ay` | Where values move, end, and are borrowed |
| LLVM | `src/output/generate.ay` | LLVM code as text |
| Link | `src/build.ay` | The program |

## LLVM code

`clang` compiles the LLVM code and links the program with the required system libraries. To see the LLVM code, write it to a file next to the program:

```sh
astry build main.ay --emit-llvm
```

This creates `main` and `main.ll`.

[Optimization](@/development/optimization.md) describes what changes with `--release`.

## Advice

`astry check` builds no program. When there are no errors, it also looks for advice in `src/check/advice.ay`.

For advice about speed, it generates the LLVM code of every function with a loop and discards it. `src/output/missed.ay` notes why a loop stays slow, and `src/command/speed.ay` writes the advice and the changed line. `src/common/advices.ay` lists the name and the reason of every advice.
