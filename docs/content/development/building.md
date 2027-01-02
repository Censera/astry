+++
title = "Building from source"
description = "Building the compiler with a released compiler."
weight = 6
+++

The compiler is written in Astry, so building it needs an [installed](@/compiler/install.md) `astry`. Use a compiler that supports `embed()` and embedded standard modules. Build from the repository root.

```sh
git clone https://github.com/Censera/astry
cd astry
astry build --release
```

The new compiler is `target/release/astry`.

This compiler contains code that the older release generated. To get one that the current source generated, build again with the new compiler. [Bootstrap](@/compiler/bootstrap.md) explains the full process.

Keep `src/` and `std/` together. After changing a [standard module](@/development/modules.md), rebuild the compiler to embed the changes.

To verify that repeated builds produce identical output, run the bootstrap script.

```sh
tests/bootstrap.sh "$(command -v astry)" target/bootstrap
target/bootstrap/three build --release
```
