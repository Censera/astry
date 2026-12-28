+++
title = "Tests"
description = "What the tests cover and how to run them."
weight = 2
+++

```sh
tests/all.sh <compiler>
```

This runs the tests of the compiler, of the language, of the commands, and of the runtime, in debug and in release. It needs `clang` and Python 3.

More checks run on their own:

| Command | Checks |
| --- | --- |
| `tests/bootstrap.sh <compiler> <folder>` | The compiler builds itself with the same result every time |
| `python3 -I tests/results.py <compiler>` | Random programs print what Python calculates |
| `python3 -I tests/memory_safety.py <compiler>` | Accepted programs have no memory mistakes |
| `python3 -I tests/docs.py <compiler>` | The examples on these pages work as shown |

GitHub Actions runs all of them for each push. [Bootstrap](@/compiler/bootstrap.md#independent-checks) explains what these checks show and what they do not.

## Examples in the documentation

`tests/docs.py` compiles each Astry example of the documentation:

- An example without `main` gets one.
- An error is written as a comment in its line, `// error:` and the message. The compiler must report exactly these errors.
- A `terminal` block after the example shows a command and its output. The output must match, except for times. `tests/docs.py <compiler> --write` replaces it with the real output.
- An example that begins with a comment such as `// shapes/circle.ay` is a file for the examples after it.
