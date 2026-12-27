#ifdef __linux__
#define _GNU_SOURCE
#include <pthread.h>
#include <sys/resource.h>
#endif

#include <errno.h>
#include <spawn.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/wait.h>

typedef struct {
    const char *bytes;
    uint64_t length;
} Text;

typedef struct {
    char *items;
    uint64_t length;
    uint64_t capacity;
} Vector;

extern char **environ;

int32_t astry_main(void);

static void finish_output(void) {
    if (fflush(stdout) != 0) {
        fputs("error: cannot write to standard output\n", stderr);
        _Exit(101);
    }
}

uint64_t astry_rt_stack_limit = 0;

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

static int argument_count;
static char **argument_words;

int main(int count, char **words) {
    argument_count = count;
    argument_words = words;
    find_stack_limit();
    int32_t code = astry_main();
    finish_output();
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

void astry_rt_print(const char *bytes, uint64_t length) {
    if (fwrite(bytes, 1, length, stdout) != length) {
        fputs("error: cannot write to standard output\n", stderr);
        _Exit(101);
    }
}

void astry_rt_eprint(const char *bytes, uint64_t length) {
    fwrite(bytes, 1, length, stderr);
}

bool astry_rt_same_text(const char *a, uint64_t a_length, const char *b, uint64_t b_length) {
    return a_length == b_length && (a_length == 0 || memcmp(a, b, a_length) == 0);
}

void *astry_rt_allocate(uint64_t count, uint64_t size) {
    uint64_t total;
    void *memory = __builtin_mul_overflow(count, size, &total) ? NULL
                                                               : malloc(total > 0 ? total : 1);
    if (memory == NULL) {
        fflush(stdout);
        fputs("error: out of memory\n", stderr);
        _Exit(101);
    }
    return memory;
}

void astry_rt_free(void *memory) {
    free(memory);
}

void astry_rt_free_text(Text *text) {
    if (((uintptr_t)text->bytes & 1) == 0) {
        free((void *)text->bytes);
    }
}

static void move_items(Vector *vector, uint64_t size, uint64_t capacity) {
    char *items = astry_rt_allocate(capacity, size);
    if (vector->length > 0) {
        memcpy(items, vector->items, vector->length * size);
    }
    vector->items = items;
    vector->capacity = capacity;
}

void astry_rt_grow(Vector *vector, uint64_t size) {
    char *full = vector->items;
    move_items(vector, size, vector->capacity > 0 ? vector->capacity * 2 : 4);
    free(full);
}

void astry_rt_copy_items(Vector *vector, uint64_t size) {
    move_items(vector, size, vector->length);
}

void astry_rt_bytes(Vector *out, const char *bytes, uint64_t length) {
    out->items = astry_rt_allocate(length, 1);
    if (length > 0) {
        memcpy(out->items, bytes, length);
    }
    out->length = length;
    out->capacity = length;
}

static bool is_valid_text(const unsigned char *bytes, uint64_t length) {
    uint64_t at = 0;
    while (at < length) {
        unsigned char first = bytes[at];
        if (first < 0x80) {
            at += 1;
            continue;
        }
        int more = first >= 0xF0 ? 3 : first >= 0xE0 ? 2 : 1;
        if (first < 0xC2 || first > 0xF4 || length - at <= (uint64_t)more) {
            return false;
        }
        uint32_t c = first & (0x3F >> more);
        for (int i = 1; i <= more; i++) {
            if ((bytes[at + i] & 0xC0) != 0x80) {
                return false;
            }
            c = c << 6 | (bytes[at + i] & 0x3F);
        }
        if ((more == 2 && c < 0x800) || (more == 3 && c < 0x10000) ||
            (c >= 0xD800 && c <= 0xDFFF) || c > 0x10FFFF) {
            return false;
        }
        at += (uint64_t)more + 1;
    }
    return true;
}

static void copy_text(Text *out, const char *bytes, size_t length) {
    char *copy = astry_rt_allocate(length, 1);
    if (length > 0) {
        memcpy(copy, bytes, length);
    }
    out->bytes = copy;
    out->length = length;
}

void astry_rt_copy_text(Text *text) {
    if (((uintptr_t)text->bytes & 1) == 0) {
        copy_text(text, text->bytes, text->length);
    }
}

void astry_rt_join(Text *out, const Text *parts, uint64_t count) {
    uint64_t length = 0;
    for (uint64_t i = 0; i < count; i++) {
        length += parts[i].length;
    }
    char *all = astry_rt_allocate(length, 1);
    char *end = all;
    for (uint64_t i = 0; i < count; i++) {
        if (parts[i].length > 0) {
            memcpy(end, parts[i].bytes, parts[i].length);
        }
        end += parts[i].length;
    }
    out->bytes = all;
    out->length = length;
}

bool astry_rt_text_from(Text *out, const char *bytes, uint64_t length) {
    if (!is_valid_text((const unsigned char *)bytes, length)) {
        return false;
    }
    copy_text(out, bytes, length);
    return true;
}

typedef struct {
    int64_t variant;
    Vector bytes;
} ReadResult;

static char *system_text(const char *bytes, uint64_t length) {
    if (length > 0 && memchr(bytes, 0, length) != NULL) {
        return NULL;
    }
    char *copy = astry_rt_allocate(length + 1, 1);
    if (length > 0) {
        memcpy(copy, bytes, length);
    }
    copy[length] = 0;
    return copy;
}

static FILE *open_file(const char *path, uint64_t length, const char *mode) {
    char *name = system_text(path, length);
    if (name == NULL) {
        return NULL;
    }
    FILE *file = fopen(name, mode);
    free(name);
    return file;
}

void astry_rt_read_file(ReadResult *out, const char *path, uint64_t path_length) {
    out->variant = 1;
    FILE *file = open_file(path, path_length, "rb");
    if (file == NULL) {
        return;
    }
    Vector bytes = {astry_rt_allocate(4096, 1), 0, 4096};
    size_t got;
    while ((got = fread(bytes.items + bytes.length, 1, bytes.capacity - bytes.length, file)) > 0) {
        bytes.length += got;
        if (bytes.length == bytes.capacity) {
            astry_rt_grow(&bytes, 1);
        }
    }
    if (ferror(file) == 0) {
        out->variant = 0;
        out->bytes = bytes;
    } else {
        free(bytes.items);
    }
    fclose(file);
}

bool astry_rt_write_file(const char *path, uint64_t path_length, const char *data,
                         uint64_t length) {
    FILE *file = open_file(path, path_length, "wb");
    if (file == NULL) {
        return false;
    }
    bool written = length == 0 || fwrite(data, 1, length, file) == length;
    return fclose(file) == 0 && written;
}

int32_t astry_rt_run(const Text *words, uint64_t count) {
    fflush(stdout);
    char **texts = astry_rt_allocate(count + 1, sizeof(char *));
    bool is_valid = true;
    for (uint64_t i = 0; i < count; i++) {
        texts[i] = system_text(words[i].bytes, words[i].length);
        is_valid = is_valid && texts[i] != NULL;
    }
    texts[count] = NULL;

    int32_t code = -1;
    pid_t process;
    int status;
    if (is_valid && posix_spawnp(&process, texts[0], NULL, NULL, texts, environ) == 0) {
        pid_t ended;
        do {
            ended = waitpid(process, &status, 0);
        } while (ended == -1 && errno == EINTR);
        if (ended == process) {
            code = WIFEXITED(status) ? WEXITSTATUS(status) : 128 + WTERMSIG(status);
        }
    }
    for (uint64_t i = 0; i < count; i++) {
        free(texts[i]);
    }
    free(texts);
    return code;
}

void astry_rt_arguments(Vector *out) {
    uint64_t count = argument_count > 0 ? (uint64_t)argument_count - 1 : 0;
    Text *texts = astry_rt_allocate(count, sizeof(Text));
    for (uint64_t i = 0; i < count; i++) {
        const char *word = argument_words[i + 1];
        if (!is_valid_text((const unsigned char *)word, strlen(word))) {
            fprintf(stderr, "error: argument %llu is not valid UTF-8\n", (unsigned long long)i + 1);
            _Exit(101);
        }
        copy_text(&texts[i], word, strlen(word));
    }
    out->items = (char *)texts;
    out->length = count;
    out->capacity = count;
}

uint64_t astry_rt_chosen_test(void) {
    return argument_count > 1 ? strtoull(argument_words[1], NULL, 10) : UINT64_MAX;
}

void astry_rt_i64_to_str(Text *out, int64_t value) {
    char buffer[32];
    int length = snprintf(buffer, sizeof buffer, "%lld", (long long)value);
    copy_text(out, buffer, (size_t)length);
}

void astry_rt_u64_to_str(Text *out, uint64_t value) {
    char buffer[32];
    int length = snprintf(buffer, sizeof buffer, "%llu", (unsigned long long)value);
    copy_text(out, buffer, (size_t)length);
}

void astry_rt_f64_to_str(Text *out, double value) {
    char buffer[40];
    int length = 0;
    for (int digits = 1; digits <= 17; digits++) {
        length = snprintf(buffer, sizeof buffer, "%.*g", digits, value);
        if (strtod(buffer, NULL) == value) {
            break;
        }
    }
    if (strspn(buffer, "-0123456789") == (size_t)length) {
        buffer[length++] = '.';
        buffer[length++] = '0';
    }
    copy_text(out, buffer, (size_t)length);
}

void astry_rt_char_to_str(Text *out, uint32_t c) {
    char buffer[4];
    size_t length;
    if (c < 0x80) {
        buffer[0] = (char)c;
        length = 1;
    } else if (c < 0x800) {
        buffer[0] = (char)(0xC0 | c >> 6);
        buffer[1] = (char)(0x80 | (c & 0x3F));
        length = 2;
    } else if (c < 0x10000) {
        buffer[0] = (char)(0xE0 | c >> 12);
        buffer[1] = (char)(0x80 | (c >> 6 & 0x3F));
        buffer[2] = (char)(0x80 | (c & 0x3F));
        length = 3;
    } else {
        buffer[0] = (char)(0xF0 | c >> 18);
        buffer[1] = (char)(0x80 | (c >> 12 & 0x3F));
        buffer[2] = (char)(0x80 | (c >> 6 & 0x3F));
        buffer[3] = (char)(0x80 | (c & 0x3F));
        length = 4;
    }
    copy_text(out, buffer, length);
}
