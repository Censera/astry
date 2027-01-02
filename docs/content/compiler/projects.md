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

`astry init` makes the current folder a project. It takes the name from the folder: in `Ping-Pong`, the project is named `ping_pong`. It never changes files that exist.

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
| `name` | The name of the program. Up to 64 lowercase English letters, digits, and `_`, starting with a letter | Required |
| `main` | The path of the main file | `src/main.ay` |

`[debug]` changes normal builds, and `[release]` changes builds with `--release`:

| Setting | Values | Default in `[debug]` | Default in `[release]` |
| --- | --- | --- | --- |
| `optimize` | `"none"` `"speed"` `"size"` | `"none"` | `"speed"` |
| `checks` | `true` `false` | `true` | `false` |
| `stack-check` | `true` `false` | `true` | The same as `checks` |
| `cpu` | `"x86-64"` `"x86-64-v2"` `"x86-64-v3"` `"x86-64-v4"` `"x86-64-dynamic"` | `"x86-64"` | `"x86-64"` |

- `checks` controls the checks that a release program leaves out, see [Debug and release](@/compiler/debug-and-release.md). They cannot be turned off in `[debug]`.
- `stack-check` stops a program when its calls go too deep.
- `optimize = "speed"` in `[debug]` gives a faster program that keeps its checks. Building it takes longer.
- `cpu` is the oldest kind of processor that the program runs on. Newer kinds have instructions that process more values at a time, so loops over arrays can run faster. `"x86-64"` runs on every 64-bit Intel and AMD processor, `"x86-64-v3"` needs AVX2, and `"x86-64-v4"` needs AVX-512. On an older processor, the program stops at its start with exit code 101:

```text
error: this program needs a newer processor (x86-64-v3)
```

`cpu = "x86-64-dynamic"` puts the code into the program twice, once for `"x86-64"` and once for `"x86-64-v3"`. The program chooses once at its start, so it runs on every 64-bit Intel and AMD processor and uses AVX2 where it is available. The program is larger, and building it takes longer. Inside [`reorder { }`](@/language/operators.md#order-of-float-math), the results of `f32` and `f64` calculations can differ slightly between the two.

## Libraries

`[libraries]` names the C libraries that the program is linked with. Their functions are declared with [`ext fn`](@/language/c-functions.md).

```toml
[libraries]
z = "system"
"lua5.4" = "system"
physics = "libs/libphysics.a"
sound = "libs/libsound.so"
```

| Value | Library |
| --- | --- |
| `"system"` | Installed on the system. The name is the one that C uses, without `lib`: `z` stands for `libz` |
| A path that ends in `.a` | Becomes part of the program |
| A path that ends in `.so` | Loaded when the program starts |

- Paths begin at the folder of `astry.toml`. For a library with a path, the name can be chosen freely.
- Names with `.` or `+` need `"` around them.
- The order does not matter. A library that needs another one does not add it, so both must be listed.
- A program finds a `.so` file by its place relative to the program. When the program moves, the file must move with it.
- `astry` links finished libraries and does not compile C.
- A library with a missing file, or one that is not installed, is an error when the program is built. `astry check` does not look for libraries.

## Advice

`[advice]` turns [advice](@/compiler/messages.md#advice) of `astry check` off. Each advice shows its name below the message:

```toml
[advice]
loop_overflow = false
```

Every advice is on by default. An unknown name is an error. `astry check FILE` uses these settings too, when the command runs inside the project.

## Format

The file supports a part of TOML: comments, sections, and settings with a text, `true`, or `false`. Any other line is an error.
