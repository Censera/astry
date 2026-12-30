const fs = require('node:fs');
const path = require('node:path');

process.chdir(__dirname);
fs.copyFileSync('../../res/astry.png', 'dist/astry.png');
fs.mkdirSync('dist', { recursive: true });
fs.copyFileSync('../../docs/syntax/astry.json', 'dist/astry.tmLanguage.json');
fs.copyFileSync('../zed/grammars/astry.wasm', 'dist/astry.wasm');
fs.copyFileSync('../../LICENSE', 'LICENSE.txt');
const runtime = path.dirname(require.resolve('web-tree-sitter'));
for (const file of ['tree-sitter.cjs', 'tree-sitter.wasm']) {
    fs.copyFileSync(path.join(runtime, file), 'dist/' + file);
}
fs.copyFileSync(path.join(runtime, 'LICENSE'), 'dist/tree-sitter-license.txt');
