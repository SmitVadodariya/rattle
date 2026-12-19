#define _XOPEN_SOURCE 700
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <sched.h>

enum { ROUNDS = 100000, SPINS = 10000000 };
static _Atomic unsigned flag, payload;
static pthread_barrier_t gate;

static void sync_all(void) {
    int rc = pthread_barrier_wait(&gate);
    if (rc && rc != PTHREAD_BARRIER_SERIAL_THREAD) abort();
}

static void wait_for(unsigned target, memory_order order) {
    for (unsigned i = 0; i < SPINS; i++) {
        if (atomic_load_explicit(&flag, order) == target) return;
        if (i % 256 == 255) sched_yield();
    }
    abort();
}

static void *writer(void *unused) {
    (void)unused;
    for (unsigned i = 1; i <= ROUNDS; i++) {
        atomic_store_explicit(&payload, 0, memory_order_relaxed);
        atomic_store_explicit(&flag, 0, memory_order_relaxed);
        sync_all();
        atomic_store_explicit(&payload, i, memory_order_relaxed);
        atomic_store_explicit(&flag, 1, memory_order_release);
        sync_all();
    }
    return NULL;
}

static void *relay(void *unused) {
    (void)unused;
    for (unsigned i = 1; i <= ROUNDS; i++) {
        sync_all();
        wait_for(1, memory_order_relaxed);
        if (atomic_fetch_add_explicit(&flag, 1, memory_order_relaxed) != 1) abort();
        sync_all();
    }
    return NULL;
}

int main(void) {
    pthread_t a, b;
    unsigned stale = 0;
    if (pthread_barrier_init(&gate, NULL, 3) ||
        pthread_create(&a, NULL, writer, NULL) || pthread_create(&b, NULL, relay, NULL)) abort();
    for (unsigned i = 1; i <= ROUNDS; i++) {
        sync_all();
        wait_for(2, memory_order_acquire);
        stale += atomic_load_explicit(&payload, memory_order_relaxed) != i;
        sync_all();
    }
    if (pthread_join(a, NULL) || pthread_join(b, NULL) || pthread_barrier_destroy(&gate)) abort();
    printf("rounds=%d stale=%u\n", ROUNDS, stale);
    return stale != 0;
}
