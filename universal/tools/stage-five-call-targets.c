#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

extern uint32_t l1_invoke(uint32_t,uint32_t);
static uint32_t next(uint32_t *s) {
    *s = *s * UINT32_C(1664525) + UINT32_C(1013904223);
    return *s;
}
int main(int argc,char **argv) {
    (void)argv;
    if(argc==2) { printf("%" PRIu32 "\n",l1_invoke(UINT32_C(0xffffffff),2)); return 0; }
    if(argc!=1) return 2;
    static const uint32_t edge[]={0,1,2,31,32,65535,65536,0x7ffffffe,0x7fffffff,0x80000000,0x80000001,0xfffffffe,0xffffffff};
    for(size_t i=0;i<sizeof(edge)/sizeof(edge[0]);i++)
      for(size_t j=0;j<sizeof(edge)/sizeof(edge[0]);j++)
        if(printf("%" PRIu32 "\n",l1_invoke(edge[i],edge[j]))<0) return 3;
    uint32_t state=39;
    for(unsigned i=0;i<4096;i++) {
        uint32_t a=next(&state), b=next(&state);
        if(printf("%" PRIu32 "\n",l1_invoke(a,b))<0) return 3;
    }
    return fflush(stdout)==0 ? 0 : 4;
}
