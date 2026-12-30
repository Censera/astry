# Astry for Neovim

Syntax highlighting and indentation for [Astry](https://github.com/Censera/astry) in [Neovim](https://neovim.io). It is tested with Neovim 0.13.

## Requirements

- [nvim-treesitter](https://github.com/nvim-treesitter/nvim-treesitter), on its `main` branch, with the programs that it needs.

## Install

1. In this folder, copy `astry.lua` into the configuration of Neovim:

   ```sh
   mkdir -p ~/.config/nvim/plugin
   cp astry.lua ~/.config/nvim/plugin/
   ```

2. Start Neovim and install the grammar:

   ```vim
   :TSInstall astry
   ```

`:TSUpdate astry` installs a newer grammar. The grammar and the highlighting rules are in [tree-sitter-astry](https://github.com/Censera/tree-sitter-astry).
