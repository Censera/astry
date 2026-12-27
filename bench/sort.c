#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>

static void sort(int32_t *items, size_t start, size_t end) {
    if (end - start < 2) return;
    int32_t pivot = items[start + (end - start) / 2];
    size_t low = start;
    size_t high = end - 1;
    for (;;) {
        while (items[low] < pivot) low++;
        while (items[high] > pivot) high--;
        if (low >= high) break;
        int32_t moved = items[low];
        items[low] = items[high];
        items[high] = moved;
        low++;
        high--;
    }
    sort(items, start, low);
    sort(items, low, end);
}

int main(void) {
    size_t count = 4000000;
    int32_t *items = malloc(count * sizeof *items);
    uint32_t state = 1;
    for (size_t i = 0; i < count; i++) {
        state = state * 1664525 + 1013904223;
        items[i] = (int32_t)(state / 256);
    }
    sort(items, 0, count);
    printf("%d %d\n", items[0], items[2000000]);
    free(items);
}
