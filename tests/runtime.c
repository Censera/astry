#include "../runtime/astry.c"

static uint64_t half = (uint64_t)1 << 63;
static Text huge[2];
static Text small[2] = {{"ab", 2}, {"c", 1}};

int32_t astry_main(void) {
    return 0;
}

static void grow_empty_items(void) {
    DynamicArray full = {NULL, half, half};
    astry_rt_grow(&full, 0);
}

static void grow_large_items(void) {
    DynamicArray full = {NULL, half / 4, half / 4};
    astry_rt_grow(&full, 8);
}

static void join_too_much(void) {
    Text out;
    astry_rt_join(&out, huge, 2);
}

static void add_too_much(void) {
    DynamicArray string = {NULL, 0, 0};
    astry_rt_add_texts(&string, huge, 2);
}

static void add_to_a_full_string(void) {
    DynamicArray string = {NULL, half, half};
    astry_rt_add_texts(&string, small, 1);
}

static void allocate_too_much(void) {
    (void)astry_rt_allocate(half, 2);
}

static void resize_too_much(void) {
    (void)astry_rt_resize(NULL, half, 2);
}

static void small_values(void) {
    Text out;
    astry_rt_join(&out, small, 2);
    DynamicArray string = {NULL, 0, 0};
    for (int i = 0; i < 100; i++) {
        astry_rt_add_texts(&string, small, 2);
    }
    DynamicArray empty = {NULL, 0, 0};
    astry_rt_grow(&empty, 0);
    bool is_right = out.length == 3 && memcmp(out.bytes, "abc", 3) == 0 &&
                    string.length == 300 && memcmp(string.items + 297, "abc", 3) == 0 &&
                    empty.capacity == 4;
    _Exit(is_right ? 0 : 1);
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
    huge[0] = (Text){"a", half};
    huge[1] = (Text){"b", half};
    expect("grow_empty_items", grow_empty_items, 101);
    expect("grow_large_items", grow_large_items, 101);
    expect("join_too_much", join_too_much, 101);
    expect("add_too_much", add_too_much, 101);
    expect("add_to_a_full_string", add_to_a_full_string, 101);
    expect("allocate_too_much", allocate_too_much, 101);
    expect("resize_too_much", resize_too_much, 101);
    expect("small_values", small_values, 0);
    fflush(stdout);
    _Exit(failures > 0);
}
