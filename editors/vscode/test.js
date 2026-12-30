const assert = require('node:assert/strict');
const fs = require('node:fs');
const tm = require('vscode-textmate');
const onig = require('vscode-oniguruma');
const { Parser, Language } = require('./dist/tree-sitter.cjs');

async function test() {
    await onig.loadWASM(fs.readFileSync(require.resolve('vscode-oniguruma/release/onig.wasm')));
    const registry = new tm.Registry({
        onigLib: Promise.resolve(onig),
        loadGrammar: async () => require('./dist/astry.tmLanguage.json')
    });
    const grammar = await registry.loadGrammar('source.astry');
    const line = '/* outer /* nested */ end */ fn main() { println("hello") }';
    const tokens = grammar.tokenizeLine(line, tm.INITIAL).tokens;
    function scope(word) {
        const at = line.indexOf(word);
        return tokens.find(t => t.startIndex <= at && at < t.endIndex).scopes.at(-1);
    }
    assert.equal(scope('end'), 'comment.block.astry');
    assert.equal(scope('main'), 'entity.name.function.astry');
    assert.equal(scope('hello'), 'string.quoted.double.astry');

    await Parser.init();
    const parser = new Parser();
    parser.setLanguage(await Language.load('dist/astry.wasm'));
    const tree = parser.parse(fs.readFileSync('../../tests/sample.ay', 'utf8'));
    const methods = tree.rootNode.namedChildren.find(n => n.type === 'apply');
    assert.deepEqual(methods.namedChildren.filter(n => n.type === 'function')
        .map(n => n.childForFieldName('name').text), ['new', 'sum']);
    tree.delete();
    parser.delete();
    registry.dispose();
}

test().catch(error => { console.error(error); process.exitCode = 1; });
