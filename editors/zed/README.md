# Astry for Zed

- `grammar/grammar.js`: the Tree-sitter grammar.
- `grammar/src/scanner.c`: reads block comments, which can be nested.
- `grammars/astry.wasm`: the built grammar that Zed loads.
- `languages/astry/`: colours, outline, indentation and brackets.

## Install

Close Zed, then link this folder into Zed's extensions:

```sh
ln -s "$PWD" ~/.local/share/zed/extensions/installed/astry
```

## After changing the grammar

```sh
cd grammar
tree-sitter generate --abi 14
tree-sitter build --wasm -o ../grammars/astry.wasm .
```
