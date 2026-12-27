#include <stdbool.h>
#include <stdio.h>
#include <stdlib.h>

enum { LIMIT = 5000000 };

static size_t primes(void) {
    bool *crossed = malloc(LIMIT);
    for (size_t i = 0; i < LIMIT; i++) crossed[i] = false;
    size_t count = 0;
    for (size_t number = 2; number < LIMIT; number++) {
        if (crossed[number]) continue;
        count++;
        for (size_t multiple = number * number; multiple < LIMIT; multiple += number)
            crossed[multiple] = true;
    }
    free(crossed);
    return count;
}

int main(void) {
    size_t total = 0;
    for (int round = 0; round < 15; round++) total += primes();
    printf("%zu\n", total);
}
