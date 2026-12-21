/* Independent native ABI observation; not used to calculate test outputs. */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>

_Static_assert(sizeof(size_t)==8 && _Alignof(size_t)==8,"AAPCS64 LP64 size_t");
_Static_assert(sizeof(void*)==8 && _Alignof(void*)==8,"AAPCS64 LP64 pointer");
_Static_assert(sizeof(uint32_t)==4 && _Alignof(uint32_t)==4,"AAPCS64 u32");

#define ROW(N) do { \
    uint32_t values[N] = {0}; \
    size_t stride = (uintptr_t)(values+1)-(uintptr_t)values; \
    printf("%s[%d,%zu,%zu,%zu]",(N)==1?"":",",(N),sizeof values,_Alignof(uint32_t[N]),stride); \
} while (0)
int main(void) {
    printf("{\"usize\":[%zu,%zu],\"pointer\":[%zu,%zu],\"u32\":[%zu,%zu],",
           sizeof(size_t),_Alignof(size_t),sizeof(void*),_Alignof(void*),sizeof(uint32_t),_Alignof(uint32_t));
    fputs("\"arrays\":[",stdout);
    ROW(1); ROW(2); ROW(3); ROW(4); ROW(5); ROW(6); ROW(7); ROW(8);
    ROW(9); ROW(10); ROW(11); ROW(12); ROW(13); ROW(14); ROW(15); ROW(16);
    ROW(17); ROW(18); ROW(19); ROW(20); ROW(21); ROW(22); ROW(23); ROW(24);
    ROW(25); ROW(26); ROW(27); ROW(28); ROW(29); ROW(30); ROW(31); ROW(32);
    return fputs("]}\n",stdout)==EOF ? 2 : 0;
}
