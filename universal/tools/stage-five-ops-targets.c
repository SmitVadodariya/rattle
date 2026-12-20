#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

extern uint32_t n2_add(uint32_t,uint32_t);
extern uint32_t n2_sub(uint32_t,uint32_t);
extern uint32_t n2_mul(uint32_t,uint32_t);
extern uint32_t n2_and(uint32_t,uint32_t);
extern uint32_t n2_copy(uint32_t,uint32_t);
extern uint32_t n2_constant(uint32_t,uint32_t);
extern uint32_t n2_mixed(uint32_t,uint32_t);

static int emit(uint32_t a, uint32_t b) {
    return printf("%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 ",%" PRIu32 "\n",
        n2_add(a,b),n2_sub(a,b),n2_mul(a,b),n2_and(a,b),n2_copy(a,b),n2_constant(a,b),n2_mixed(a,b));
}

static uint32_t next(uint32_t *s) {
    *s = *s * UINT32_C(1664525) + UINT32_C(1013904223);
    return *s;
}

int main(int argc, char **argv) {
    (void)argv;
    if (argc == 2) {
        printf("%" PRIu32 "\n", n2_add(UINT32_C(0xffffffff), 2));
        return 0;
    }
    if (argc != 1) return 2;
    static const uint32_t edge[] = {0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff};
    for (size_t i=0; i<sizeof(edge)/sizeof(edge[0]); ++i)
        for (size_t j=0; j<sizeof(edge)/sizeof(edge[0]); ++j)
            if (emit(edge[i],edge[j]) < 0) return 3;
    uint32_t state=39;
    for (unsigned i=0;i<4096;++i) {
        uint32_t a=next(&state);
        uint32_t b=next(&state);
        if (emit(a,b) < 0) return 3;
    }
    return fflush(stdout)==0 ? 0 : 4;
}
