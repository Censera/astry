+++
title = "Editors"
description = "Syntax highlighting for Zed, Neovim, and Helix."
weight = 7
+++

These editors can highlight and indent `.ay` files. They use the same grammar, [tree-sitter-astry](https://github.com/Censera/tree-sitter-astry).

| Editor | Tested with |
| --- | --- |
| [Zed](#zed) | 1.33.0 |
| [Neovim](#neovim) | 0.13 |
| [Helix](#helix) | 25.07.1 |

The editors do not show errors from the compiler. [`astry check`](@/compiler/commands.md) reports them in a terminal.

## Zed

The extension is not in Zed's list of extensions yet. It is installed from a folder, which needs `git` and Rust from [rustup](https://rustup.rs).

1. Download the repository:

   ```sh
   git clone --depth 1 https://github.com/Censera/astry
   ```

2. In Zed, open the command palette and run `zed: install dev extension`.
3. Choose the folder `astry/editors/zed`. Zed uses the extension from there, so the folder must stay.

## Neovim

This needs [nvim-treesitter](https://github.com/nvim-treesitter/nvim-treesitter), on its `main` branch, with the programs that it lists as requirements.

1. Download the configuration:

   ```sh
   curl -fL --create-dirs -o ~/.config/nvim/plugin/astry.lua \
     https://raw.githubusercontent.com/Censera/astry/entry/editors/neovim/astry.lua
   ```

2. Start Neovim and install the grammar:

   ```text
   :TSInstall astry
   ```

`:TSUpdate astry` installs a newer grammar.

## Helix

This needs `git` and a C compiler. The program is called `helix` instead of `hx` on some systems.

1. Download the rules for highlighting and indentation:

   ```sh
   curl -fL --create-dirs --output-dir ~/.config/helix/runtime/queries/astry \
     --remote-name-all \
     https://raw.githubusercontent.com/Censera/astry/entry/editors/helix/queries/{highlights,indents}.scm
   ```

2. Add the content of [`languages.toml`](https://github.com/Censera/astry/blob/entry/editors/helix/languages.toml) to the file `~/.config/helix/languages.toml`. The line with `use-grammars` must be at the top. It limits the next step to the grammar of Astry, and the other languages keep working.
3. Download and build the grammar:

   ```sh
   hx --grammar fetch
   hx --grammar build
   ```

`hx --health astry` shows whether Helix found everything. To update, repeat all steps.
