#include <stdio.h>
#include <stdlib.h>

static void blend(float *a, const float *b, size_t count) {
    for (size_t i = 0; i < count; i++) a[i] = a[i] * 0.9f + b[i] * 0.1f;
}

int main(void) {
    size_t count = 20000;
    float *a = malloc(count * sizeof *a);
    float *b = malloc(count * sizeof *b);
    for (size_t i = 0; i < count; i++) {
        a[i] = (float)(i % 100);
        b[i] = (float)(i % 7 + 1);
    }
    for (int round = 0; round < 60000; round++) blend(a, b, count);
    printf("%.9g\n", a[9]);
    free(a);
    free(b);
}
