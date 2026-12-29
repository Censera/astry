#include <stdint.h>
#include <stdio.h>

static int steps(uint64_t start) {
    uint64_t n = start;
    int count = 0;
    while (n != 1) {
        n = n % 2 == 0 ? n / 2 : n * 3 + 1;
        count++;
    }
    return count;
}

int main(void) {
    int longest = 0;
    uint64_t best = 0;
    for (uint64_t start = 1; start < 3000000; start++) {
        int count = steps(start);
        if (count > longest) {
            longest = count;
            best = start;
        }
    }
    printf("%lu %d\n", best, longest);
}
