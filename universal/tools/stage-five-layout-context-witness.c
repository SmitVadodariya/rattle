/* Independent compiler/runner geometry witness, not a Rattle ABI model. */
typedef __SIZE_TYPE__ native_usize;
typedef __UINT32_TYPE__ word32;
typedef word32 seven_u32[7];
#define PROBE(f, T) unsigned f(void) { return (unsigned)sizeof(T); } \
                    unsigned f##_align(void) { return (unsigned)_Alignof(T); }
PROBE(usize, native_usize)
PROBE(pointer, void *)
PROBE(array7, seven_u32)
#ifndef __wasm__
#include <stdio.h>
int main(void) {
    printf("{\"usize\":[%u,%u],\"NonNull\":[%u,%u],\"[u32;7]\":[%u,%u]}\n",
        usize(),usize_align(),pointer(),pointer_align(),array7(),array7_align());
    return 0;
}
#endif
