+++
title = "Tests"
description = "The behavior checks and how to run them."
weight = 7
+++

The tests are behavior checks. Each one shows that Astry behaves as expected in the cases that it runs. Passing tests do not show that the language or a program is safe, because a mistake can be in a case that no test contains.

```sh
tests/all.sh <compiler>
```

This runs the tests of the compiler, of the language, of the commands, and of the runtime, in debug and in release. It needs `clang` and Python 3.

Names after the compiler run only these tests, each in debug and in release:

```sh
tests/all.sh <compiler> fmt command
```

The debug run of `programs` takes most of the time. `programs-release` runs the same tests in release only.

More checks run on their own:

| Command | Expected behavior in the cases that it runs |
| --- | --- |
| `tests/bootstrap.sh <compiler> <folder>` | The compiler builds itself with the same result every time |
| `python3 -I tests/results.py <compiler>` | Random programs print what Python calculates |
| `python3 -I tests/memory_safety.py <compiler>` | AddressSanitizer and MemorySanitizer find no memory mistake in random programs that the compiler accepts |
| `python3 -I tests/manual_memory.py <compiler>` | Debug programs stop at each mistake in `unsafe`, and only there |
| `python3 -I tests/compiler_memory.py <compiler>` | The same tools find none in the compiler itself, also with damaged source files |
| `python3 -I tests/weakened.py <compiler>` | `tests/memory_safety.py` notices when a rule of the compiler is missing |
| `python3 -I tests/c_structs.py <compiler>` | Random structs keep their values on the way to C and back |
| `python3 -I tests/docs.py <compiler>` | The examples on these pages work as shown |

GitHub Actions runs all of them except `tests/weakened.py` for each push. [Bootstrap](@/compiler/bootstrap.md#independent-checks) explains what these checks show and what they do not.

## Saved answers

Most tests of the language are programs with the answer that the compiler must give:

| File | Content |
| --- | --- |
| `tests/programs-1.txt` to `programs-4.txt` | Programs and their errors in a short form |
| `tests/display.txt` | Programs and their errors as `astry` shows them |
| `tests/damaged-1.txt` to `damaged-4.txt` | Only answers. Four tests change `tests/sample.ay` and `tests/shading.ay` in 1000 ways each, always the same, and compare the errors |

```text
===
--- main.ay
mod main
--- answer
E [main.ay][1][5] a program needs `fn main` in its main file
```

`===` starts a test, `---` starts a file or the answer. When an answer differs, the test fails and writes all new answers to `target/`, so that the files can be compared.

Tests that run a program are functions with `![test]` in the other `.ay` files of `tests/`. `tests/test_command.py` tests the commands.

## Examples in the documentation

`tests/docs.py` compiles each Astry example of the documentation:

- An example without `main` gets one.
- An error is written as a comment in its line, `// error:` and the message. The compiler must report exactly these errors.
- A `terminal` block after the example shows a command and its output. The output must match, except for times. `tests/docs.py <compiler> --write` replaces it with the real output.
- An example that begins with a comment such as `// shapes/circle.ay` is a file for the examples after it.
