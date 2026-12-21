
typedef __UINT8_TYPE__ u8;
typedef __INT32_TYPE__ i32;
typedef __UINT64_TYPE__ u64;
typedef unsigned __int128 u128;
typedef __int128 i128;
_Static_assert(sizeof(void*)==4,"only wasm32 this round");
_Static_assert(sizeof(u128)==16 && _Alignof(u128)==16,"Wasm Basic C ABI int128");
static __attribute__((unused,noreturn)) void trap(void){__builtin_trap();}
static __attribute__((unused)) void ready(u8 flag){if(!flag)trap();}
i128 source_distance(u64 v0, u64 v1) {
u8 live0=1;
u8 live1=1;
i128 v2;
u8 live2 __attribute__((unused))=0;
i128 v3;
u8 live3 __attribute__((unused))=0;
i128 v4;
u8 live4 __attribute__((unused))=0;
v3=((i128)(ready(live1), v1)); live3=1u;
v4=((i128)(ready(live0), v0)); live4=1u;
if (__builtin_sub_overflow((ready(live3), v3), (ready(live4), v4), &v2)) { trap(); }
live2=1u;
return (ready(live2), v2);
trap();
}
