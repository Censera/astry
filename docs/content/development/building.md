+++
title = "Building from source"
description = "Building the compiler with a released compiler."
weight = 2
+++

The compiler is written in Astry, so building it needs an [installed](@/compiler/install.md) `astry`. Version 0.1.4 and later build the source directly. Version 0.1.3 needs the [bootstrap script](#building-with-version-0-1-3).

```sh
git clone https://github.com/Censera/astry
cd astry
astry build --release
```

The new compiler is `target/release/astry`.

This compiler contains code that the older release generated. To get one that the current source generated, build again with the new compiler. [Bootstrap](@/compiler/bootstrap.md) explains the full process.

Keep `src/` and `std/` together when building from source. After a change to a file in `std/`, rebuild the compiler to update its [copy of the library](@/development/compiler.md#standard-modules).

## Building with version 0.1.3

Version 0.1.3 cannot include the files of the standard library in the compiler. The bootstrap script writes them into a temporary copy of the source for the first build. The later builds use the original source.

```sh
tests/bootstrap.sh "$(command -v astry)" target/bootstrap
target/bootstrap/three build --release
```
