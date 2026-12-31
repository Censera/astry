#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <pthread.h>
#include <stdbool.h>
#include <sys/wait.h>
#include <unistd.h>

uint16_t *test_allocate(size_t count);
uint16_t *test_resize(uint16_t *memory, size_t count);
void test_free(uint16_t *memory);

static const size_t half = SIZE_MAX / 2 + 1;

static void allocate_too_much(void) {
    (void)test_allocate(half);
}

static void resize_too_much(void) {
    (void)test_resize(NULL, half);
}

static void foreign_memory(void) {
    uint16_t *memory = malloc(sizeof *memory);
    if (!memory) _Exit(1);
    memory[0] = 42;
    memory = test_resize(memory, 4);
    if (memory[0] != 42) {
        _Exit(1);
    }
    memory[3] = 1;
    test_free(memory);
}

static void *worker(void *unused) {
    for (int i = 0; i < 400; i++) {
        uint16_t *memory = test_allocate(1);
        memory[0] = (uint16_t)i;
        memory = test_resize(memory, 2);
        if (memory[0] != (uint16_t)i) {
            _Exit(1);
        }
        test_free(memory);
    }
    return NULL;
}

static void concurrent_memory(void) {
    pthread_t threads[4];
    for (int i = 0; i < 4; i++) {
        if (pthread_create(&threads[i], NULL, worker, NULL) != 0) {
            _Exit(1);
        }
    }
    for (int i = 0; i < 4; i++) {
        if (pthread_join(threads[i], NULL) != 0) _Exit(1);
    }
}

static bool overflow(const char *name, void (*work)(void)) {
    fflush(stdout);
    pid_t child = fork();
    if (child < 0) return false;
    if (child == 0) {
        freopen("/dev/null", "w", stderr);
        work();
        _Exit(2);
    }
    int status;
    if (waitpid(child, &status, 0) != child) return false;
    bool ok = WIFEXITED(status) && WEXITSTATUS(status) == 101;
    printf("%s  %s\n", ok ? "ok    " : "failed", name);
    return ok;
}

int32_t run_checks(void) {
    bool allocated = overflow("allocate_too_much", allocate_too_much);
    bool resized = overflow("resize_too_much", resize_too_much);
    foreign_memory();
    puts("ok      foreign_memory");
    concurrent_memory();
    puts("ok      concurrent_memory");
    return !allocated || !resized;
}
