# Astry for Zed

Syntax highlighting for [Astry](https://github.com/Censera/astry) in the [Zed](https://zed.dev) editor.

- `extension.toml`: the description of the extension, and the commit of the grammar that it uses.
- `languages/astry/`: colors, outline, indentation, and brackets.

The grammar is in [tree-sitter-astry](https://github.com/Censera/tree-sitter-astry).

## Install from this folder

1. Install Rust with [rustup](https://rustup.rs), which Zed needs for extensions from a folder.
2. In Zed, run `zed: install dev extension` from the command palette.
3. Choose this folder. Zed downloads the grammar and builds it.

## Use a newer grammar

1. Set `rev` in `extension.toml` to the new commit of `tree-sitter-astry`.
2. When the grammar has new names, add them to `languages/astry/highlights.scm`.
3. In Zed, open the list of extensions and select **Rebuild** for Astry.
