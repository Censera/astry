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
    function scope(line, word) {
        const tokens = grammar.tokenizeLine(line, tm.INITIAL).tokens;
        const at = line.indexOf(word);
        assert.notEqual(at, -1);
        return tokens.find(t => t.startIndex <= at && at < t.endIndex).scopes.at(-1);
    }

    const line = '/* outer /* nested */ end */ fn main() { println("hello") }';
    assert.equal(scope(line, 'end'), 'comment.block.astry');
    assert.equal(scope(line, 'main'), 'entity.name.function.astry');
    assert.equal(scope(line, 'hello'), 'string.quoted.double.astry');

    const embedded = 'pub const SOURCE = embed("file.ay")';
    assert.equal(scope(embedded, 'embed'), 'keyword.control.astry');
    assert.equal(scope(embedded, 'file.ay'), 'string.quoted.double.astry');

    const snippets = require('./snippets.json');
    const library = fs.readFileSync('../../src/std.ay', 'utf8');
    const modules = [...library.matchAll(/"([a-z0-9]+)" -> Module::found/g)].map(m => m[1]);
    assert.deepEqual(snippets['Import standard module'].body.split('|')[1].split(','), modules);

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
