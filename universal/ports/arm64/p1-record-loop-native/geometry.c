/* A distinct native data-layout witness for this closed scalar-only record. */
#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
struct pair { uint32_t left; uint32_t right; };
_Static_assert(sizeof(uint32_t)==4 && _Alignof(uint32_t)==4,"u32");
_Static_assert(sizeof(void*)==8 && _Alignof(void*)==8,"AArch64 LP64 pointer");
_Static_assert(sizeof(struct pair)==8 && _Alignof(struct pair)==4,"private pair geometry");
_Static_assert(offsetof(struct pair,left)==0 && offsetof(struct pair,right)==4,"private pair order");
int main(void) {
    return printf("{\"u32\":[%zu,%zu],\"pointer\":[%zu,%zu],\"pair\":[%zu,%zu,%zu,%zu]}\n",
                  sizeof(uint32_t),_Alignof(uint32_t),sizeof(void*),_Alignof(void*),
                  sizeof(struct pair),_Alignof(struct pair),offsetof(struct pair,left),offsetof(struct pair,right))<0 ? 2 : 0;
}
