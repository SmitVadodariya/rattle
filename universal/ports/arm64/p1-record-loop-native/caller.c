/* Native ABI input/output recorder; not a reimplementation of the P1 function. */
#include <inttypes.h>
#include <stdio.h>
extern uint32_t rattle_composed(uint32_t, uint32_t);
int main(void) {
    uint32_t a,b;
    int status;
    while ((status=scanf("%" SCNu32 " %" SCNu32,&a,&b))==2)
        if (printf("%" PRIu32 "\n",rattle_composed(a,b))<0) return 2;
    if (status!=EOF || ferror(stdin) || fflush(stdout)==EOF) return 2;
    return 0;
}
