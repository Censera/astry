#include <spawn.h>
#include <stdio.h>
#include <sys/resource.h>
#include <sys/wait.h>

extern char **environ;

int main(int count, char **words) {
    pid_t child;
    int status;
    struct rusage used;
    if (count < 2 || posix_spawn(&child, words[1], NULL, NULL, words + 1, environ) != 0) return 1;
    if (wait4(child, &status, 0, &used) < 0 || status != 0) return 1;
    fprintf(stderr, "%ld\n", used.ru_maxrss);
}
