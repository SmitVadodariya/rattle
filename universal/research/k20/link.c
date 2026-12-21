/* Narrow C-to-authenticated-Wasm ABI, wholly inside one unshared wasm32 memory.
 * Constructors return a private by-value span; next/drop borrow the actual caller
 * iterator in place. Bytes and counts come from checked K10 layout, not the host.
 */
typedef __UINT32_TYPE__ u32;
typedef __UINTPTR_TYPE__ uptr;
extern u32 k20_workspace[128];
extern u32 *k20_init(const u32 *array);
extern u32 *k20_next(u32 *iter);
extern u32 k20_drop_iter(u32 *iter);
_Static_assert(sizeof(uptr)==4 && sizeof(u32)==4, "only wasm32 K10 geometry");

void core_init(const u32 *array,u32 *iterator){
    const u32 *result=k20_init(array);
    if(result!=k20_workspace+16)__builtin_trap();
    for(u32 n=0;n<9;n++)iterator[n]=result[n];
}

void core_next(u32 *iterator,u32 *option){
    const u32 *result=k20_next(iterator);
    if(result!=k20_workspace+32)__builtin_trap();
    option[0]=result[0];option[1]=result[1];
}

void core_drop(u32 *iterator){
    if(k20_drop_iter(iterator)!=0)__builtin_trap();
}

#ifndef SOURCE_MUTANT
extern u32 actual_rattle_040_main(void);
#define MAIN actual_rattle_040_main
#else
extern u32 source_mutant_040_main(void);
#define MAIN source_mutant_040_main
#endif
void _start(void) {
    if(MAIN()!=0)__builtin_trap();
}
