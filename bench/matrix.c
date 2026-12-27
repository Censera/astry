#include <stdio.h>
#include <stdlib.h>

enum { SIZE = 700 };

static void multiply(const double *a, const double *b, double *result) {
    for (size_t row = 0; row < SIZE; row++)
        for (size_t middle = 0; middle < SIZE; middle++) {
            double factor = a[row * SIZE + middle];
            for (size_t column = 0; column < SIZE; column++)
                result[row * SIZE + column] += factor * b[middle * SIZE + column];
        }
}

int main(void) {
    size_t count = SIZE * SIZE;
    double *a = malloc(count * sizeof *a);
    double *b = malloc(count * sizeof *b);
    double *result = malloc(count * sizeof *result);
    for (size_t i = 0; i < count; i++) {
        a[i] = (double)(i % 10);
        b[i] = (double)(i % 7);
        result[i] = 0.0;
    }
    multiply(a, b, result);
    printf("%.17g\n", result[SIZE + 5]);
    free(a);
    free(b);
    free(result);
}
