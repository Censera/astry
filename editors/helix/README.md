# Astry for Helix

- `languages.toml`: the settings for `.ay` files, and the commit of the grammar.
- `queries/`: highlighting and indentation. Helix has its own names for some colors, so it does not use the rules of the grammar.

The steps to install it are in [Editors](https://astry.censera.space/compiler/editors/#helix).

To use a newer grammar, set `rev` in `languages.toml` to the new commit of [tree-sitter-astry](https://github.com/Censera/tree-sitter-astry).
