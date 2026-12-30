# Astry for Helix

Syntax highlighting and indentation for [Astry](https://github.com/Censera/astry) in [Helix](https://helix-editor.com). It is tested with Helix 25.07.1.

- `languages.toml`: the settings for `.ay` files, and the commit of the grammar.
- `queries/`: highlighting and indentation.

## Install

The last step needs `git` and a C compiler. The program is called `helix` instead of `hx` on some systems.

1. In this folder, copy the files into the configuration of Helix:

   ```sh
   mkdir -p ~/.config/helix/runtime/queries/astry
   cp queries/*.scm ~/.config/helix/runtime/queries/astry/
   cp -i languages.toml ~/.config/helix/
   ```

   If you already have a `languages.toml`, answer `n` and add the content to your file. The line with `use-grammars` must be at the top. It limits the next step to the grammar of Astry, and the other languages keep working.

2. Download and build the grammar:

   ```sh
   hx --grammar fetch
   hx --grammar build
   ```

`hx --health astry` shows whether Helix found everything.

## Use a newer grammar

Set `rev` in `languages.toml` to the new commit of [tree-sitter-astry](https://github.com/Censera/tree-sitter-astry), and repeat step 2.
