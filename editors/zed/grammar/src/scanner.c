#include "tree_sitter/parser.h"

enum { BLOCK_COMMENT, INSIDE_TEXT, RECOVERY };

void *tree_sitter_astry_external_scanner_create(void) { return NULL; }
void tree_sitter_astry_external_scanner_destroy(void *state) {}
unsigned tree_sitter_astry_external_scanner_serialize(void *state, char *buffer) { return 0; }
void tree_sitter_astry_external_scanner_deserialize(void *state, const char *buffer, unsigned n) {}

bool tree_sitter_astry_external_scanner_scan(void *state, TSLexer *lexer, const bool *valid) {
    if (!valid[BLOCK_COMMENT] || (valid[INSIDE_TEXT] && !valid[RECOVERY])) {
        return false;
    }
    while (lexer->lookahead == ' ' || (lexer->lookahead >= '\t' && lexer->lookahead <= '\r')) {
        lexer->advance(lexer, true);
    }
    unsigned depth = 0;
    do {
        int32_t first = lexer->lookahead;
        if (lexer->eof(lexer)) {
            return false;
        }
        lexer->advance(lexer, false);
        if (first == '/' && lexer->lookahead == '*') {
            depth += 1;
            lexer->advance(lexer, false);
        } else if (depth > 0 && first == '*' && lexer->lookahead == '/') {
            depth -= 1;
            lexer->advance(lexer, false);
        } else if (depth == 0) {
            return false;
        }
    } while (depth > 0);
    lexer->result_symbol = BLOCK_COMMENT;
    return true;
}
