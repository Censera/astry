+++
title = "Commands"
description = "All commands and options of the compiler."
weight = 2
+++

```text
astry <command> [<file>] [<options>]
```

| Command | Description |
| --- | --- |
| `astry new <name>` | Creates a project in a new folder |
| `astry init [<name>]` | Makes the current folder a project |
| `astry check` | Looks for errors and shows advice. Builds nothing |
| `astry build` | Builds the program |
| `astry run` | Builds the program and starts it |
| `astry test` | Runs the tests |
| `astry format [<path>...]` | Rewrites the files in [one style](@/compiler/format.md) |

`check`, `build`, `run`, and `test` take the main file, such as `astry run main.ay`. In a project, no file is needed. `format` takes any number of files and folders, and then rewrites only these. With `--check`, it only shows what it would change.

## Options

| Option | Commands | Description |
| --- | --- | --- |
| `--release` | `build` `run` `test` | Builds a fast program, see [Debug and release](@/compiler/debug-and-release.md) |
| `--no-stack-check` | `build` `run` `test` | Does not stop when calls go too deep |
| `--jobs <n>` | `test` | Runs up to `n` tests at the same time |
| `-o <name>` | `build` | Chooses the file to write |
| `--emit-llvm` | `build` | Also writes the LLVM code |
| `-- <words>` | `run` | Gives words to the program |
| `-h` `--help` | | Shows the help |
| `-V` `--version` | | Shows the version |

`tokens <file>` and `parse <file>` show how the compiler reads a file. They are for work on the compiler.

## Output

- Results of a program and of `test` go to standard output. Progress and errors go to standard error.
- `run` ends with the exit code of the program.
- In a terminal, the current step and its time stand in the last line until it ends.
- Colors are used only in a terminal, and not when `NO_COLOR` is set.
