#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

typedef struct {
    uint32_t (*code)(void *values, uint32_t x);
    void *values;
} Function;

static void change(uint32_t *items, size_t count, Function step) {
    for (size_t i = 0; i < count; i++) items[i] = step.code(step.values, items[i]);
}

static uint32_t add(void *amount, uint32_t x) { return x + *(uint32_t *)amount; }

static uint32_t mix(void *amount, uint32_t x) { return x ^ *(uint32_t *)amount; }

static uint32_t halve(void *calls, uint32_t x) {
    *(uint64_t *)calls += 1;
    return x >> 1;
}

static Function function(uint32_t (*code)(void *, uint32_t), uint32_t amount) {
    uint32_t *kept = malloc(sizeof *kept);
    *kept = amount;
    return (Function){code, kept};
}

int main(void) {
    Function steps[] = {
        function(add, 7), function(mix, 1234567), function(add, 99), function(mix, 7654321),
    };
    size_t count = 1000;
    uint32_t *items = malloc(count * sizeof *items);
    for (size_t i = 0; i < count; i++) items[i] = (uint32_t)i;
    uint64_t calls = 0;
    for (int round = 0; round < 200000; round++) {
        change(items, count, steps[round % 4]);
        if (round % 2 == 0) change(items, count, (Function){halve, &calls});
    }
    printf("%lu %u\n", calls, items[7]);
    for (size_t i = 0; i < 4; i++) free(steps[i].values);
    free(items);
}
