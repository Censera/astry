+++
title = "Install"
description = "Installing the compiler on Linux."
weight = 1
+++

## Requirements

- Linux on x86-64, with glibc 2.34 or newer. This includes Ubuntu 22.04 and later versions.
- `clang` 15 or newer. `astry` uses it to build programs. The compiler is tested with `clang` 15, 18, and 23.

## Steps

1. Install `clang`. On Ubuntu:

   ```sh
   sudo apt install clang
   ```

2. Download the compiler from the last release:

   ```sh
   curl -LO https://github.com/Censera/astry/releases/latest/download/astry-linux-x86_64
   ```

3. Make it a command. The folder `~/.local/bin` must be in `PATH`.

   ```sh
   chmod +x astry-linux-x86_64
   mkdir -p ~/.local/bin
   mv astry-linux-x86_64 ~/.local/bin/astry
   ```

4. Check the result:

   ```sh
   astry --version
   ```

Each [release](https://github.com/Censera/astry/releases) lists its changes. To update, repeat steps 2 and 3. To uninstall, delete the file `~/.local/bin/astry`.

To build the compiler from its source, see [Building from source](@/development/building.md).
