/* AAPCS64 input/output recorder, no implementation of the projected function. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
extern uint32_t rattle_checked_array(size_t index, uint32_t seed);
int main(void) {
    uint64_t index;
    uint32_t seed;
    int n;
    while ((n=scanf("%" SCNu64 " %" SCNu32,&index,&seed))==2)
        if (printf("%" PRIu32 "\n",rattle_checked_array((size_t)index,seed))<0) return 2;
    if (n!=EOF || ferror(stdin) || fflush(stdout)==EOF) return 2;
    return 0;
}
