// Translation experiment. Flags encode width, signedness, operation and mode.
// Inputs/outputs carry bits. A separate flag represents the semantics' none.
typedef unsigned long long U;
typedef long long I;
_Static_assert(sizeof(int)==4 && sizeof(U)==8, "layout");
static unsigned present;
unsigned defined_result(void) { return present; }

U evaluate(U x, U y, unsigned flags) {
    unsigned wide = flags & 1, sign = flags & 2, rem = flags & 4, mode = flags >> 3;
    U mask = wide ? ~0ULL : 0xffffffffULL;
    U high = (mask >> 1) + 1;
    x &= mask;
    y &= mask;
    present = 0;
    if (mode >= 3 || y == 0) return 0;
    if (sign && x == high && y == mask) {
        if (mode == 0) return 0;
        present = 1;
        if (rem) return 0;
        return mode == 1 ? high : high - 1;
    }
    present = 1;
    if (!sign) return rem ? x % y : x / y;
    I a = wide ? (I)x : (int)x;
    I b = wide ? (I)y : (int)y;
    return (U)(rem ? a % b : a / b) & mask;
}

#ifndef __wasm__
#include <stdio.h>
int main(void) {
    U row[3];
    for (;;) {
        size_t n = fread(row,1,sizeof row,stdin);
        if (!n && feof(stdin) && !ferror(stdin)) break;
        if (n != sizeof row || row[2] > 31) return 2;
        U value = evaluate(row[0],row[1],(unsigned)row[2]);
        U out[2] = {defined_result(),value};
        if (fwrite(out,sizeof out,1,stdout)!=1) return 3;
    }
    return fflush(stdout)!=0;
}
#endif
