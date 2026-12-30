+++
title = "Building from source"
description = "Building the compiler with a released compiler."
weight = 2
+++

The compiler is written in Astry, so building it needs an [installed](@/compiler/install.md) `astry`. The last release always builds the current source.

```sh
git clone https://github.com/Censera/astry
cd astry
astry build --release
```

The new compiler is `target/release/astry`.

This compiler contains code that the older release generated. To get one that the current source generated, build again with the new compiler. [Bootstrap](@/compiler/bootstrap.md) explains the full process.

After changing `runtime/astry.c` or the modules in `std/`, run `python3 -I runtime/embed.py` before building to update the [embedded sources](@/development/compiler.md#runtime).
