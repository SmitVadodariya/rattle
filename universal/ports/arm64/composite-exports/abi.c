/* Native C ABI consumer; neither function body is implemented here. */
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>

extern uint32_t rattle_composed(uint32_t, uint32_t);
extern uint32_t rattle_checked_array(uint64_t, uint32_t);

int main(void) {
    uint64_t j; uint32_t a, b; int n;
    while ((n = scanf("%" SCNu64 " %" SCNu32 " %" SCNu32, &j, &a, &b)) == 3) {
        uint32_t v = rattle_checked_array(j, a);
        uint32_t x = rattle_composed(v, b);
        uint32_t y = rattle_checked_array(j, rattle_composed(b, a));
        if (printf("%" PRIu32 " %" PRIu32 " %" PRIu32 "\n", v, x, y) < 0) return 3;
    }
    return (n == EOF && !ferror(stdin) && fflush(stdout) == 0) ? 0 : 2;
}
