#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct Node {
    uint32_t value;
    struct Node *children;
    size_t count;
    size_t room;
} Node;

static void push(Node *node, Node child) {
    if (node->count == node->room) {
        node->room = node->room == 0 ? 4 : node->room * 2;
        node->children = realloc(node->children, node->room * sizeof child);
    }
    node->children[node->count++] = child;
}

static Node grow(int depth, uint32_t *state) {
    *state = *state * 1664525 + 1013904223;
    Node node = {*state / 65536, NULL, 0, 0};
    if (depth > 0) {
        uint32_t count = node.value % 5 + 1;
        for (uint32_t i = 0; i < count; i++) push(&node, grow(depth - 1, state));
    }
    return node;
}

static uint64_t sum(const Node *node) {
    uint64_t total = node->value;
    for (size_t i = 0; i < node->count; i++) total += sum(&node->children[i]);
    return total;
}

static void drop(Node *node) {
    for (size_t i = 0; i < node->count; i++) drop(&node->children[i]);
    free(node->children);
}

int main(void) {
    uint32_t state = 1;
    uint64_t total = 0;
    for (int i = 0; i < 200; i++) {
        Node tree = grow(9, &state);
        total += sum(&tree);
        drop(&tree);
    }
    printf("%lu\n", total);
}
