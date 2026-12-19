#define _XOPEN_SOURCE 700
#include <pthread.h>
#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>

enum { BATCH = 1024, REPEATS = 128 };
static _Atomic unsigned data[BATCH], flag[BATCH];
static pthread_barrier_t gate;

static void sync_pair(void) {
    int rc = pthread_barrier_wait(&gate);
    if (rc && rc != PTHREAD_BARRIER_SERIAL_THREAD) abort();
}

static void *producer(void *unused) {
    (void)unused;
    for (int mode=0; mode<4; mode++) {
        for (int round=0; round<REPEATS; round++) {
            for (int i=0; i<BATCH; i++) {
                atomic_store_explicit(data+i,0,memory_order_relaxed);
                atomic_store_explicit(flag+i,0,memory_order_relaxed);
            }
            sync_pair();
            for (int i=0; i<BATCH; i++) {
                atomic_store_explicit(data+i,1,memory_order_relaxed);
                if (mode & 2) atomic_store_explicit(flag+i,1,memory_order_release);
                else atomic_store_explicit(flag+i,1,memory_order_relaxed);
            }
            sync_pair();
        }
    }
    return NULL;
}

int main(void) {
    pthread_t thread;
    if (pthread_barrier_init(&gate,NULL,2) || pthread_create(&thread,NULL,producer,NULL)) return 2;
    for (int mode=0; mode<4; mode++) {
        unsigned counts[4]={0};
        for (int round=0; round<REPEATS; round++) {
            sync_pair();
            for (int step=0; step<BATCH; step++) {
                int i = round%2 ? BATCH-1-step : step;
                unsigned f = (mode & 1) ? atomic_load_explicit(flag+i,memory_order_acquire)
                                         : atomic_load_explicit(flag+i,memory_order_relaxed);
                unsigned d = atomic_load_explicit(data+i,memory_order_relaxed);
                if (f>1 || d>1) abort();
                counts[2*f+d]++;
            }
            sync_pair();
        }
        printf("W%dR%d %u %u %u %u\n",mode>>1,mode&1,counts[0],counts[1],counts[2],counts[3]);
        fflush(stdout);
        if (mode==3 && counts[2]) return 1;
    }
    if (pthread_join(thread,NULL) || pthread_barrier_destroy(&gate)) return 2;
    return 0;
}
