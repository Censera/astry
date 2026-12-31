const vscode = require('vscode');
const { Parser, Language } = require('./dist/tree-sitter.cjs');

const kind = vscode.SymbolKind;
const kinds = new Map([
    ['function', kind.Function], ['operator', kind.Operator],
    ['struct', kind.Struct], ['field', kind.Field],
    ['enum', kind.Enum], ['variant', kind.EnumMember],
    ['second_name', kind.TypeParameter], ['apply', kind.Class]
]);

function range(node) {
    const start = node.startPosition;
    const end = node.endPosition;
    return new vscode.Range(start.row, start.column, end.row, end.column);
}

function symbols(parent) {
    const result = [];
    for (const node of parent.namedChildren) {
        if (node.type === 'fields') {
            result.push(...symbols(node));
            continue;
        }
        let type = kinds.get(node.type);
        if (node.type === 'binding' && parent.type === 'source_file') {
            type = node.firstChild.type === 'const' ? kind.Constant : kind.Variable;
        }
        if (node.type === 'function' && parent.type === 'apply') type = kind.Method;
        if (type === undefined) continue;
        const name = node.childForFieldName('name');
        if (!name || name.isMissing) continue;
        const item = new vscode.DocumentSymbol(name.text, node.type, type, range(node), range(name));
        if (['struct', 'enum', 'variant', 'apply'].includes(node.type)) {
            item.children = symbols(node);
        }
        result.push(item);
    }
    return result;
}

exports.activate = async function (context) {
    await Parser.init();
    const language = await Language.load(context.asAbsolutePath('dist/astry.wasm'));
    const parser = new Parser();
    parser.setLanguage(language);
    context.subscriptions.push(
        { dispose: () => parser.delete() },
        vscode.languages.registerDocumentSymbolProvider('astry', {
            provideDocumentSymbols(document) {
                const tree = parser.parse(document.getText());
                if (!tree) return [];
                try {
                    return symbols(tree.rootNode);
                } finally {
                    tree.delete();
                }
            }
        })
    );
};
