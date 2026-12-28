+++
title = "Projects"
description = "Creating a project and changing its settings."
weight = 3
+++

A project is a folder with the file `astry.toml`. In a project, commands need no file name.

```sh
astry new hello
cd hello
astry run
```

`astry new` creates these files:

```text
hello/
  astry.toml
  .gitignore
  src/
    main.ay
```

`astry init` makes the current folder a project. It never changes files that exist.

`astry build` writes the program to `target/debug/hello`, or to `target/release/hello` with `--release`. Commands also work in the folders inside a project.

## Settings

```toml
name = "hello"
main = "src/main.ay"

[debug]
optimize = "speed"

[release]
checks = true
```

| Setting | Description | Without it |
| --- | --- | --- |
| `name` | The name of the program. Up to 64 English letters, digits, `_`, and `-`, starting with a letter | Required |
| `main` | The path of the main file | `src/main.ay` |

`[debug]` changes normal builds, and `[release]` changes builds with `--release`:

| Setting | Values | Default in `[debug]` | Default in `[release]` |
| --- | --- | --- | --- |
| `optimize` | `"none"` `"speed"` `"size"` | `"none"` | `"speed"` |
| `checks` | `true` `false` | `true` | `false` |
| `stack-check` | `true` `false` | `true` | The same as `checks` |

- `checks` controls the checks that a release program leaves out, see [Debug and release](@/compiler/debug-and-release.md). They cannot be turned off in `[debug]`.
- `stack-check` stops a program when its calls go too deep.
- `optimize = "speed"` in `[debug]` gives a faster program that keeps its checks. Building it takes longer.

The file supports a part of TOML: comments, sections, and settings with a text, `true`, or `false`. Any other line is an error.
