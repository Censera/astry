#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { SLOTS = 65536 };

typedef struct {
    char *letters;
    size_t length;
} Name;

typedef struct {
    size_t *slots;
    Name *names;
    int *counts;
    size_t count;
    size_t room;
} Words;

static size_t slot_of(const Words *words, Name name) {
    uint32_t hash = 2166136261;
    for (size_t i = 0; i < name.length; i++) {
        hash = (hash ^ (uint8_t)name.letters[i]) * 16777619;
    }
    size_t slot = hash % SLOTS;
    for (;;) {
        size_t at = words->slots[slot];
        if (at == 0) return slot;
        Name found = words->names[at - 1];
        if (found.length == name.length &&
            memcmp(found.letters, name.letters, name.length) == 0) {
            return slot;
        }
        slot = (slot + 1) % SLOTS;
    }
}

static void add(Words *words, Name name) {
    size_t slot = slot_of(words, name);
    size_t at = words->slots[slot];
    if (at > 0) {
        words->counts[at - 1]++;
        free(name.letters);
        return;
    }
    if (words->count == words->room) {
        words->room = words->room == 0 ? 4 : words->room * 2;
        words->names = realloc(words->names, words->room * sizeof *words->names);
        words->counts = realloc(words->counts, words->room * sizeof *words->counts);
    }
    words->names[words->count] = name;
    words->counts[words->count++] = 1;
    words->slots[slot] = words->count;
}

static void push(char **letters, size_t *length, size_t *room, char letter) {
    if (*length == *room) {
        *room = *room == 0 ? 4 : *room * 2;
        *letters = realloc(*letters, *room);
    }
    (*letters)[(*length)++] = letter;
}

int main(void) {
    char *text = NULL;
    size_t length = 0, room = 0;
    uint32_t state = 1;
    for (int i = 0; i < 2000000; i++) {
        state = state * 1664525 + 1013904223;
        uint32_t number = state / 65536 % 30000;
        do {
            push(&text, &length, &room, (char)(number % 26 + 97));
            number /= 26;
        } while (number != 0);
        push(&text, &length, &room, ' ');
    }
    Words words = {calloc(SLOTS, sizeof(size_t)), NULL, NULL, 0, 0};
    for (int round = 0; round < 5; round++) {
        char *letters = NULL;
        size_t used = 0, space = 0;
        for (size_t i = 0; i < length; i++) {
            if (text[i] == ' ') {
                Name name = {malloc(used), used};
                memcpy(name.letters, letters, used);
                add(&words, name);
                free(letters);
                letters = NULL;
                used = 0;
                space = 0;
            } else {
                push(&letters, &used, &space, text[i]);
            }
        }
        free(letters);
    }
    size_t best = 0;
    for (size_t i = 0; i < words.count; i++) {
        if (words.counts[i] > words.counts[best]) best = i;
    }
    Name name = words.names[best];
    printf("%zu %.*s %d\n", words.count, (int)name.length, name.letters, words.counts[best]);
    for (size_t i = 0; i < words.count; i++) free(words.names[i].letters);
    free(words.names);
    free(words.counts);
    free(words.slots);
    free(text);
}
