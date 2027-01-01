+++
title = "Building from source"
description = "Building the compiler with a released compiler."
weight = 2
+++

The compiler is written in Astry, so building it needs an [installed](@/compiler/install.md) `astry`. Use a compiler that supports `embed()` and embedded standard modules. Build from the repository root.

```sh
git clone https://github.com/Censera/astry
cd astry
astry build --release
```

The new compiler is `target/release/astry`.

This compiler contains code that the older release generated. To get one that the current source generated, build again with the new compiler. [Bootstrap](@/compiler/bootstrap.md) explains the full process.

To verify that repeated builds produce identical output, run the bootstrap script.

```sh
tests/bootstrap.sh "$(command -v astry)" target/bootstrap
target/bootstrap/three build --release
```

Keep `src/` and `std/` together when building from source. After changing the runtime or a registered standard module, rebuild the compiler to refresh the [embedded sources](@/development/compiler.md#runtime).
