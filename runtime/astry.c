#ifdef __linux__
#define _GNU_SOURCE
#include <pthread.h>
#include <sys/resource.h>
#endif

#include <signal.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

int32_t astry_main(void);

static void report_kept_memory(void);

static void finish_output(void) {
    if (fflush(stdout) != 0) {
        fputs("error: cannot write to standard output\n", stderr);
        _Exit(101);
    }
}

_Thread_local uint64_t astry_rt_stack_limit = 0;

static void find_stack_limit(void) {
#ifdef __linux__
    pthread_attr_t attributes;
    void *lowest;
    size_t size;
    if (pthread_getattr_np(pthread_self(), &attributes) != 0) {
        return;
    }
    if (pthread_attr_getstack(&attributes, &lowest, &size) == 0) {
        uint64_t end = (uint64_t)lowest + size;
        const uint64_t most = 1 << 30;
        struct rlimit limit;
        if (getrlimit(RLIMIT_STACK, &limit) == 0 && limit.rlim_cur == RLIM_INFINITY &&
            size > most) {
            size = most;
        }
        const uint64_t room = 256 << 10;
        astry_rt_stack_limit = end - size + (room < size / 4 ? room : size / 4);
    }
    pthread_attr_destroy(&attributes);
#endif
}

void astry_rt_enter(void) {
    if (astry_rt_stack_limit == 0) {
        find_stack_limit();
    }
}

#ifdef __linux__
static uint64_t stack_bottom = 0;

static void stop_deep_calls(int signal_number, siginfo_t *info, void *context) {
    (void)context;
    const uint64_t near = 2 << 20;
    uint64_t place = (uint64_t)info->si_addr;
    if (place < stack_bottom + near && place + near > stack_bottom) {
        static const char message[] = "error: calls are nested too deeply\n";
        ssize_t written = write(STDERR_FILENO, message, sizeof message - 1);
        (void)written;
        _Exit(101);
    }
    signal(signal_number, SIG_DFL);
}

__attribute__((noinline)) static void watch_stack(void) {
    static char room[64 << 10];
    struct sigaction before;
    struct rlimit limit;
    pthread_attr_t attributes;
    void *lowest;
    size_t size;
    if (sigaction(SIGSEGV, NULL, &before) != 0 || before.sa_handler != SIG_DFL ||
        getrlimit(RLIMIT_STACK, &limit) != 0 || limit.rlim_cur == RLIM_INFINITY ||
        pthread_getattr_np(pthread_self(), &attributes) != 0) {
        return;
    }
    bool is_known = pthread_attr_getstack(&attributes, &lowest, &size) == 0;
    pthread_attr_destroy(&attributes);
    stack_t other = {.ss_sp = room, .ss_size = sizeof room};
    if (!is_known || sigaltstack(&other, NULL) != 0) {
        return;
    }
    stack_bottom = (uint64_t)lowest;
    struct sigaction action = {.sa_sigaction = stop_deep_calls, .sa_flags = SA_SIGINFO | SA_ONSTACK};
    sigemptyset(&action.sa_mask);
    sigaction(SIGSEGV, &action, NULL);
}
#else
static void watch_stack(void) {}
#endif

static int argument_count;
static char **argument_words;

int main(int count, char **words) {
    argument_count = count;
    argument_words = words;
    find_stack_limit();
    watch_stack();
    int32_t code = astry_main();
    finish_output();
    report_kept_memory();
    return code;
}

_Noreturn void astry_rt_stop(const char *file, uint64_t file_length, uint32_t line,
                             uint32_t column, const char *message, uint64_t message_length) {
    fflush(stdout);
    fputs("error: ", stderr);
    fwrite(message, 1, message_length, stderr);
    fputs("\n  ", stderr);
    fwrite(file, 1, file_length, stderr);
    fprintf(stderr, ":%u:%u\n", line, column);
    _Exit(101);
}

_Noreturn void astry_rt_out_of_memory(void) {
    fflush(stdout);
    fputs("error: out of memory\n", stderr);
    _Exit(101);
}

static uint64_t product(uint64_t a, uint64_t b) {
    uint64_t total;
    if (__builtin_mul_overflow(a, b, &total)) {
        astry_rt_out_of_memory();
    }
    return total;
}

static uint64_t larger_room(uint64_t room, uint64_t first) {
    return room > 0 ? product(room, 2) : first;
}

static void *resized(void *memory, uint64_t count, uint64_t size) {
    uint64_t total = product(count, size);
    memory = realloc(memory, total > 0 ? total : 1);
    if (memory == NULL) {
        astry_rt_out_of_memory();
    }
    return memory;
}

const char *astry_rt_argument(size_t index) {
    return index < (size_t)argument_count ? argument_words[index] : NULL;
}

uint64_t astry_rt_chosen_test(void) {
    return argument_count > 1 ? strtoull(argument_words[1], NULL, 10) : UINT64_MAX;
}

#define LOCATION const char *file, uint64_t file_length, uint32_t line, uint32_t column
#define HERE file, file_length, line, column

typedef struct {
    const char *file;
    uint64_t file_length;
    uint32_t line;
    uint32_t column;
} Location;

typedef struct {
    uint64_t start;
    uint64_t size;
    uint8_t *filled;
    uint8_t *owned;
    Location made;
    bool is_alive;
} Block;

typedef struct {
    uint64_t start;
    uint64_t size;
    Location freed;
    bool is_moved;
} Freed;

enum { LOOK, PUT, REPLACE, TAKE };

#define PAGE ((uint64_t)16384)
#define GAP ((uint64_t)16)
#define REMEMBERED ((uint64_t)1 << 14)

static uint64_t region;
static uint64_t region_size;
static uint64_t region_first;
static uint64_t region_used;
static uint64_t region_ready;
static Block *blocks;
static uint64_t block_count;
static uint64_t block_room;
static uint64_t dead_blocks;
static uint64_t last_block;
static Freed freed_blocks[REMEMBERED];
static uint64_t freed_count;
static pthread_mutex_t memory_lock = PTHREAD_MUTEX_INITIALIZER;

static void unlock_memory(const int *held) {
    (void)held;
    pthread_mutex_unlock(&memory_lock);
}

#define LOCK_MEMORY __attribute__((cleanup(unlock_memory))) int held = pthread_mutex_lock(&memory_lock)

static _Noreturn void stop_memory(const char *message, const Location *other, LOCATION) {
    char text[4600];
    int length = other == NULL
                     ? snprintf(text, sizeof text, "%s", message)
                     : snprintf(text, sizeof text, "%s %.*s:%u:%u", message,
                                (int)(other->file_length < 4096 ? other->file_length : 4096),
                                other->file, other->line, other->column);
    astry_rt_stop(HERE, text, (uint64_t)length);
}

static bool is_checked(uint64_t address) {
    return region != 0 && address >= region && address - region < region_size;
}

static uint64_t block_after(uint64_t address) {
    uint64_t low = 0;
    uint64_t high = block_count;
    while (low < high) {
        uint64_t middle = low + (high - low) / 2;
        if (blocks[middle].start <= address) {
            low = middle + 1;
        } else {
            high = middle;
        }
    }
    return low;
}

static bool is_in(const Block *block, uint64_t address) {
    return address >= block->start && address - block->start <= block->size;
}

static Block *find_block(uint64_t address, LOCATION) {
    if (last_block < block_count && blocks[last_block].is_alive &&
        is_in(&blocks[last_block], address)) {
        return &blocks[last_block];
    }
    uint64_t after = block_after(address);
    if (after > 0 && blocks[after - 1].is_alive) {
        if (is_in(&blocks[after - 1], address)) {
            last_block = after - 1;
            return &blocks[after - 1];
        }
        if (address - blocks[after - 1].start < blocks[after - 1].size + GAP) {
            stop_memory("this pointer is outside the memory from", &blocks[after - 1].made, HERE);
        }
    }
    uint64_t kept = freed_count < REMEMBERED ? freed_count : REMEMBERED;
    for (uint64_t i = 1; i <= kept; i++) {
        const Freed *freed = &freed_blocks[(freed_count - i) % REMEMBERED];
        if (address >= freed->start && address - freed->start <= freed->size) {
            stop_memory(freed->is_moved ? "this memory was moved by the `resize` at"
                                        : "this memory was already freed at",
                        &freed->freed, HERE);
        }
    }
    if (after == 0 && block_count > 0 && blocks[0].is_alive && blocks[0].start - address <= GAP) {
        stop_memory("this pointer is outside the memory from", &blocks[0].made, HERE);
    }
    if (address - region >= region_first && address - region < region_used) {
        stop_memory("this memory was already freed", NULL, HERE);
    }
    stop_memory("this pointer is outside the memory from `alloc`", NULL, HERE);
}

static uint8_t bits_in_byte(uint64_t from, uint64_t to) {
    uint8_t mask = (uint8_t)(0xFF << from % 8);
    return to / 8 == from / 8 ? mask & (uint8_t)((1 << to % 8) - 1) : mask;
}

static bool has_bit(const uint8_t *bits, uint64_t from, uint64_t to, bool wanted) {
    uint8_t flip = wanted ? 0x00 : 0xFF;
    while (from < to) {
        if (((bits[from / 8] ^ flip) & bits_in_byte(from, to)) != 0) {
            return true;
        }
        from = (from / 8 + 1) * 8;
    }
    return false;
}

static void set_bits(uint8_t *bits, uint64_t from, uint64_t to, bool value) {
    while (from < to) {
        if (from % 8 == 0 && to - from >= 64) {
            memset(bits + from / 8, value ? 0xFF : 0, (to - from) / 8);
            from += (to - from) / 8 * 8;
            continue;
        }
        uint8_t mask = bits_in_byte(from, to);
        bits[from / 8] = value ? bits[from / 8] | mask : bits[from / 8] & (uint8_t)~mask;
        from = (from / 8 + 1) * 8;
    }
}

static bool holds_owner(const Block *block, uint64_t from, uint64_t to) {
    return block->owned != NULL && has_bit(block->owned, from, to, true);
}

static uint8_t *new_bits(uint64_t size) {
    uint8_t *bits = calloc(size / 8 + 1, 1);
    if (bits == NULL) {
        astry_rt_out_of_memory();
    }
    return bits;
}

static void release_pages(uint64_t from, uint64_t to) {
    from = (from + PAGE - 1) / PAGE * PAGE;
    to = to / PAGE * PAGE;
    if (from < to) {
        madvise((void *)from, to - from, MADV_DONTNEED);
    }
}

static void forget_dead_blocks(void) {
    uint64_t kept = 0;
    uint64_t end = region + region_first;
    uint64_t at = 0;
    while (at < block_count) {
        if (blocks[at].is_alive) {
            end = blocks[at].start + blocks[at].size;
            blocks[kept] = blocks[at];
            kept += 1;
            at += 1;
            continue;
        }
        uint64_t from = blocks[at].start;
        while (at < block_count && !blocks[at].is_alive) {
            at += 1;
        }
        uint64_t to = at < block_count ? blocks[at].start : region + region_used;
        uint64_t before = from - region < PAGE ? region : from - PAGE;
        release_pages(before > end ? before : end, to);
    }
    block_count = kept;
    dead_blocks = 0;
    last_block = 0;
}

static void reserve_region(void) {
    for (uint64_t size = (uint64_t)1 << 44; size >= (uint64_t)1 << 30; size /= 2) {
        void *memory = mmap(NULL, size, PROT_NONE, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE,
                            -1, 0);
        if (memory != MAP_FAILED) {
            region = (uint64_t)memory;
            region_size = size;
            region_first = size / 4;
            region_used = region_first;
            region_ready = region_first;
            return;
        }
    }
    astry_rt_out_of_memory();
}

static Block *new_block(uint64_t count, uint64_t size, Location made) {
    uint64_t total = product(count, size);
    if (region == 0) {
        reserve_region();
    }
    uint64_t left = region_size - region_used;
    if (left < 2 * GAP || total > left - 2 * GAP) {
        astry_rt_out_of_memory();
    }
    uint64_t end = region_used + (total + GAP - 1) / GAP * GAP + GAP;
    if (end > region_ready) {
        const uint64_t step = (uint64_t)1 << 20;
        uint64_t ready = (end + step - 1) / step * step;
        ready = ready < region_size ? ready : region_size;
        if (mprotect((void *)(region + region_ready), ready - region_ready,
                     PROT_READ | PROT_WRITE) != 0) {
            astry_rt_out_of_memory();
        }
        region_ready = ready;
    }
    if (block_count == block_room) {
        block_room = larger_room(block_room, 64);
        blocks = resized(blocks, block_room, sizeof(Block));
    }
    Block *block = &blocks[block_count];
    *block = (Block){region + region_used, total, new_bits(total), NULL, made, true};
    block_count += 1;
    region_used = end;
    return block;
}

static void end_block(Block *block, bool is_moved, LOCATION) {
    block->is_alive = false;
    free(block->filled);
    free(block->owned);
    freed_blocks[freed_count % REMEMBERED] =
        (Freed){block->start, block->size, {HERE}, is_moved};
    freed_count += 1;
    release_pages(block->start, block->start + block->size);
    dead_blocks += 1;
    if (dead_blocks > block_count - dead_blocks + 1024) {
        forget_dead_blocks();
    }
}

static Block *whole_block(uint64_t start, const char *message, LOCATION) {
    Block *block = find_block(start, HERE);
    if (block->start != start) {
        stop_memory(message, &block->made, HERE);
    }
    return block;
}

void *astry_rt_allocate_checked(uint64_t count, uint64_t size, LOCATION) {
    LOCK_MEMORY;
    return (void *)new_block(count, size, (Location){HERE})->start;
}

void astry_rt_free_checked(void *memory, LOCATION) {
    LOCK_MEMORY;
    if (!is_checked((uint64_t)memory)) {
        free(memory);
        return;
    }
    Block *block = whole_block(
        (uint64_t)memory, "`free` needs the pointer to the start of the memory from", HERE);
    if (holds_owner(block, 0, block->size)) {
        stop_memory("a place in this memory still holds a value, take it out with `own` first",
                    NULL, HERE);
    }
    end_block(block, false, HERE);
}

void *astry_rt_resize_checked(void *memory, uint64_t count, uint64_t size, LOCATION) {
    LOCK_MEMORY;
    if (memory == NULL) {
        return (void *)new_block(count, size, (Location){HERE})->start;
    }
    if (!is_checked((uint64_t)memory)) {
        return resized(memory, count, size);
    }
    const char *message = "`resize` needs the pointer to the start of the memory from";
    Location made = whole_block((uint64_t)memory, message, HERE)->made;
    Block *new = new_block(count, size, made);
    Block *old = find_block((uint64_t)memory, HERE);
    uint64_t kept = old->size < new->size ? old->size : new->size;
    if (holds_owner(old, kept, old->size)) {
        stop_memory("this cuts off a place that still holds a value, take it out with `own` first",
                    NULL, HERE);
    }
    void *moved = (void *)new->start;
    memcpy(moved, memory, kept);
    memcpy(new->filled, old->filled, kept / 8 + 1);
    set_bits(new->filled, kept, (kept / 8 + 1) * 8, false);
    if (old->owned != NULL) {
        new->owned = new_bits(new->size);
        memcpy(new->owned, old->owned, kept / 8 + 1);
        set_bits(new->owned, kept, (kept / 8 + 1) * 8, false);
    }
    end_block(old, true, HERE);
    return moved;
}

static Block *block_with(const char *base, int64_t index, uint64_t count, uint64_t size,
                         uint64_t *from, LOCATION) {
    if (base == NULL) {
        stop_memory("this pointer is `None`, so it points to nothing", NULL, HERE);
    }
    if (!is_checked((uint64_t)base)) {
        return NULL;
    }
    Block *block = find_block((uint64_t)base, HERE);
    __int128 first = (__int128)((uint64_t)base - block->start) + (__int128)index * size;
    if (first < 0 || first + (__int128)count * size > block->size ||
        (size == 0 && first > block->size)) {
        stop_memory("this place is outside the memory from", &block->made, HERE);
    }
    *from = (uint64_t)first;
    return block;
}

void *astry_rt_place(char *base, int64_t index, uint64_t size, int32_t access, bool owns,
                     LOCATION) {
    LOCK_MEMORY;
    uint64_t from;
    Block *block = block_with(base, index, 1, size, &from, HERE);
    char *place = base + index * (int64_t)size;
    if (block == NULL) {
        return place;
    }
    uint64_t to = from + size;
    if (access == PUT) {
        if (holds_owner(block, from, to)) {
            stop_memory("this place still holds a value, take it out or replace it without `let`",
                        NULL, HERE);
        }
        set_bits(block->filled, from, to, true);
    } else if (has_bit(block->filled, from, to, false)) {
        stop_memory("this place is empty, put a value in it with `let` first", NULL, HERE);
    }
    if (access == TAKE) {
        set_bits(block->filled, from, to, false);
        if (block->owned != NULL) {
            set_bits(block->owned, from, to, false);
        }
    } else if (owns && access != LOOK) {
        if (block->owned == NULL) {
            block->owned = new_bits(block->size);
        }
        set_bits(block->owned, from, to, true);
    }
    return place;
}

void *astry_rt_point(char *base, int64_t index, uint64_t size, bool is_inside, LOCATION) {
    LOCK_MEMORY;
    if (base == NULL && index == 0 && !is_inside) {
        return NULL;
    }
    uint64_t from;
    if (is_inside) {
        block_with(base, index, 1, size, &from, HERE);
    } else if (base == NULL) {
        block_with(base, index, 0, size, &from, HERE);
    } else if (is_checked((uint64_t)base)) {
        const Block *block = find_block((uint64_t)base, HERE);
        __int128 to = (__int128)((uint64_t)base - block->start) + (__int128)index * size;
        if (to < 0 || to > block->size) {
            stop_memory("this pointer would leave the memory from", &block->made, HERE);
        }
    }
    return base + index * (int64_t)size;
}

void *astry_rt_fill_checked(char *base, int64_t start, uint64_t count, uint64_t size, LOCATION) {
    LOCK_MEMORY;
    uint64_t from;
    Block *block = count == 0 ? NULL : block_with(base, start, count, size, &from, HERE);
    if (block != NULL) {
        if (holds_owner(block, from, from + count * size)) {
            stop_memory("a place here still holds a value, take it out with `own` first", NULL,
                        HERE);
        }
        set_bits(block->filled, from, from + count * size, true);
    }
    return base + start * (int64_t)size;
}

void astry_rt_look_for_end(const char *text, LOCATION) {
    LOCK_MEMORY;
    if (!is_checked((uint64_t)text)) {
        return;
    }
    const Block *block = find_block((uint64_t)text, HERE);
    for (uint64_t at = (uint64_t)text - block->start; at < block->size; at++) {
        if (has_bit(block->filled, at, at + 1, false)) {
            break;
        }
        if (((const char *)block->start)[at] == 0) {
            return;
        }
    }
    stop_memory("this text has no zero byte at its end", NULL, HERE);
}

void astry_rt_let_c_write(void *memory, LOCATION) {
    LOCK_MEMORY;
    if (is_checked((uint64_t)memory)) {
        Block *block = find_block((uint64_t)memory, HERE);
        set_bits(block->filled, (uint64_t)memory - block->start, block->size, true);
    }
}

void astry_rt_same_memory(const void *from, const void *to, LOCATION) {
    LOCK_MEMORY;
    bool is_known = is_checked((uint64_t)from);
    if (is_known != is_checked((uint64_t)to) ||
        (is_known && find_block((uint64_t)from, HERE) != find_block((uint64_t)to, HERE))) {
        stop_memory("these pointers belong to different memory, so there is no distance", NULL,
                    HERE);
    }
}

static void report_kept_memory(void) {
    for (uint64_t i = 0; i < block_count; i++) {
        if (blocks[i].is_alive) {
            const Location *made = &blocks[i].made;
            stop_memory("this memory was never freed", NULL, made->file, made->file_length,
                        made->line, made->column);
        }
    }
}
