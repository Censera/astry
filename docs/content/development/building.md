+++
title = "Building from source"
description = "Building the compiler with a released compiler."
weight = 1
+++

The compiler is written in Astry, so building it needs an [installed](@/compiler/install.md) `astry`. The last release always builds the current source.

```sh
git clone https://github.com/Censera/astry
cd astry
astry build --release
```

The new compiler is `target/release/astry`.

This compiler contains code that the older release generated. To get one that the current source generated, build again with the new compiler. [Bootstrap](@/compiler/bootstrap.md) explains the full process.

## Runtime

`runtime/astry.c` holds the C code that is part of every program. The compiler contains a copy of it in `src/runtime.ay`. After a change to the C file, update the copy:

```sh
python3 -I runtime/embed.py
```
