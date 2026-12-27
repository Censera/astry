#include <stdio.h>
#include <stdlib.h>
#include <string.h>

int main(void) {
    char *names[1000] = {0};
    size_t length = 0;
    for (int i = 0; i < 4000000; i++) {
        char number[16];
        int digits = snprintf(number, sizeof number, "%d", i);
        char *name = malloc(5 + (size_t)digits + 1);
        memcpy(name, "item ", 5);
        memcpy(name + 5, number, (size_t)digits + 1);
        length += 5 + (size_t)digits;
        free(names[i % 1000]);
        names[i % 1000] = name;
    }
    printf("%zu %s\n", length, names[7]);
    for (size_t i = 0; i < 1000; i++) free(names[i]);
}
