+++
title = "Bootstrap"
description = "How the compiler builds itself, and what a successful bootstrap shows."
weight = 6
+++

The Astry compiler is written in Astry. Building it therefore needs an existing Astry compiler. This process is called a bootstrap.

## Steps

1. An existing compiler with `embed()` and embedded standard modules builds compiler 1.
2. Compiler 1 builds the original source. The result is compiler 2.
3. Compiler 2 builds the same source. The result is compiler 3.

Compiler 1 contains code that the older release generated. Compilers 2 and 3 both contain code that the current source generates, so they can be compared.

## Conditions

A bootstrap is successful when all of these conditions are met:

- The last release builds the source.
- Compilers 2 and 3 are identical, byte for byte.
- Compilers 2 and 3 write identical LLVM code.
- A repeated build, and a build from another folder, give the same LLVM code.
- A compiler that is built in debug writes the same LLVM code as one that is built in release.
- Compiler 3 passes all tests, in debug and in release.

For each push, GitHub Actions checks these conditions on Ubuntu 24.04. It repeats them on Ubuntu 22.04 and compares the LLVM code of both systems. A release file is made only when every check passes.

To check the conditions, except for the tests:

```sh
tests/bootstrap.sh <compiler> <folder for the results>
```

To run the tests:

```sh
tests/all.sh <compiler>
```

## What it does not show

A successful bootstrap shows that the compiler builds itself in a stable and repeatable way. It does not show that the compiler is correct. A compiler can repeat its own mistake in every round, and all results still match.

It does not prove:

- memory safety of compiled programs
- soundness of the ownership analysis
- correct output for every program

## Independent checks

These checks use evidence from outside the compiler. They can find mistakes, but cannot prove that there are none.

| Check | What it compares |
| --- | --- |
| `tests/results.py` | The output of random programs with answers that Python calculates |
| `tests/memory_safety.py` | Programs that the ownership analysis accepts, run with AddressSanitizer and MemorySanitizer |
| `tests/manual_memory.py` | Random `unsafe` programs with a record of the memory that Python keeps |
| `tests/compiler_memory.py` | The compiler itself, run with the same sanitizers |
| `tests/weakened.py` | The safety check with compilers from which one rule is removed |
| `tests/c_structs.py` | Random structs that are passed to C code compiled by `clang`, and returned from it |
| `tests/runtime.sh` | Sizes that are too large, passed directly to the runtime |
| `tests/origin.sh` | The compiler with one that starts from a different compiler |

All checks that are written in Python and use random programs print a seed. The same seed creates the same programs again.

### Memory safety

The sanitizers of `clang` report memory that is used after it was freed, places outside a value, memory that is never freed, and values that are read before they are set. A program that the compiler accepts without `unsafe` must have none of these.

The checks also show that they can find mistakes:

- `tests/memory_safety.py` and `tests/compiler_memory.py` first run programs with mistakes on purpose. When one is not found, the check fails.
- `tests/weakened.py` removes one rule of the ownership analysis at a time. The compiler then accepts programs that it must refuse, and the random programs must find a mistake.
- `tests/manual_memory.py` knows for each mistake in `unsafe` at which line and with which message a debug program has to stop. It also checks that programs without a mistake do not stop.

### Second origin

The first Astry compiler, Astry 0, is written in Rust. `tests/origin.sh` starts from it and builds each later version of the compiler with the version before it. The final compiler is identical to the one that starts from the last release.

The historical build uses the bootstrap script from commit `48d1b5f` to reach a compiler that supports `embed()`. The current bootstrap script builds directly from source.

This shows that the released compilers did not add anything that is missing from the source. Two steps apply a small patch from `tests/origin/`. All steps use the same `clang`, so the check does not cover mistakes in `clang`.

The check needs the Astry 0 compiler, which is not part of this repository. GitHub Actions does not run it.
