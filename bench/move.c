#include <stdio.h>
#include <stdlib.h>

typedef struct { float x, y, z, vx, vy, vz; } Body;

static void step(Body *bodies, size_t count, float time) {
    for (size_t i = 0; i < count; i++) {
        Body *body = &bodies[i];
        body->x += body->vx * time;
        body->y += body->vy * time;
        body->z += body->vz * time;
        if (body->x > 100.0f) body->vx = -body->vx;
    }
}

int main(void) {
    size_t count = 20000;
    Body *bodies = malloc(count * sizeof *bodies);
    for (size_t i = 0; i < count; i++) {
        float at = (float)(i % 100);
        bodies[i] = (Body){at, at, at, 1.0f, 2.0f, 3.0f};
    }
    for (int round = 0; round < 12000; round++) step(bodies, count, 0.01f);
    printf("%.9g\n", bodies[7].y);
    free(bodies);
}
