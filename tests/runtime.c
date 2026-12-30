#include "../runtime/astry.c"
#include <sys/wait.h>

static uint64_t half = (uint64_t)1 << 63;

int32_t astry_main(void) {
    return 0;
}

static void allocate_too_much(void) {
    (void)astry_rt_allocate_checked(half, 2, "test", 4, 1, 1);
}

static void resize_too_much(void) {
    (void)astry_rt_resize_checked(NULL, half, 2, "test", 4, 1, 1);
}

static int failures = 0;

static void expect(const char *name, void (*work)(void), int wanted) {
    fflush(stdout);
    pid_t child = fork();
    if (child == 0) {
        freopen("/dev/null", "w", stderr);
        work();
        _Exit(2);
    }
    int status = 0;
    waitpid(child, &status, 0);
    bool is_right = WIFEXITED(status) && WEXITSTATUS(status) == wanted;
    printf("%s  %s\n", is_right ? "ok    " : "failed", name);
    failures += !is_right;
}

__attribute__((constructor)) static void run_all(void) {
    expect("allocate_too_much", allocate_too_much, 101);
    expect("resize_too_much", resize_too_much, 101);
    fflush(stdout);
    _Exit(failures > 0);
}
