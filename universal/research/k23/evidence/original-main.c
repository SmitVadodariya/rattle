
typedef __UINT8_TYPE__ u8;
typedef __INT32_TYPE__ i32;
typedef __UINT64_TYPE__ u64;
typedef unsigned __int128 u128;
typedef __int128 i128;
_Static_assert(sizeof(void*)==4,"only wasm32 this round");
_Static_assert(sizeof(u128)==16 && _Alignof(u128)==16,"Wasm Basic C ABI int128");
static __attribute__((unused,noreturn)) void trap(void){__builtin_trap();}
static __attribute__((unused)) void ready(u8 flag){if(!flag)trap();}
typedef struct { u128 f1; u8 f0; } R;
_Static_assert(sizeof(R)==32 && _Alignof(R)==16,"private aggregate extent/alignment");
_Static_assert(__builtin_offsetof(R,f1)==0,"MIR physical field offset");
_Static_assert(__builtin_offsetof(R,f0)==16,"MIR physical field offset");
u128 source_add(u64, u64);
i128 source_distance(u64, u64);
u8 source_sign(i128);
u8 rattle_lowered_main(void) {
u8 v0;
u8 live0 __attribute__((unused))=0;
volatile R v1;
u8 live1 __attribute__((unused))=0;
u128 v2;
u8 live2 __attribute__((unused))=0;
u8 v3;
u8 live3 __attribute__((unused))=0;
u8 v4;
u8 live4 __attribute__((unused))=0;
u8 v5;
u8 live5 __attribute__((unused))=0;
u128 v6;
u8 live6 __attribute__((unused))=0;
u128 v7;
u8 live7 __attribute__((unused))=0;
u128 v8;
u8 live8 __attribute__((unused))=0;
u128 v9;
u8 live9 __attribute__((unused))=0;
u8 v10;
u8 live10 __attribute__((unused))=0;
i128 v11;
u8 live11 __attribute__((unused))=0;
v2=source_add(((u64)0xffffffffffffffffull), ((u64)0x2ull)); live2=1u;
v1.f0=((u8)0x7ull);
v1.f1=(ready(live2), v2);
live1=1u;
v6=(ready(live1), v1.f1); live6=1u;
v7=((u128)((((u128)0x1ull)<<64) | (u128)0x0ull)); live7=1u;
v3=((ready(live6), v6) > (ready(live7), v7)); live3=1u;
if ((ready(live3), v3)) {
} else {
goto end1;
}
v9=(ready(live1), v1.f1); live9=1u;
v8=((ready(live9), v9) >> 64u); live8=1u;
v4=((ready(live8), v8) == ((u128)((((u128)0x0ull)<<64) | (u128)0x1ull))); live4=1u;
if ((ready(live4), v4)) {
} else {
goto end1;
}
v11=source_distance(((u64)0x3ull), ((u64)0x2ull)); live11=1u;
v10=source_sign((ready(live11), v11)); live10=1u;
v5=((ready(live10), v10) == ((u8)0x1ull)); live5=1u;
if ((ready(live5), v5)) {
} else {
goto end1;
}
v0=(ready(live1), v1.f0); live0=1u;
goto end0;
end1: ;
v0=((u8)0x0ull); live0=1u;
end0: ;
return (ready(live0), v0);
trap();
}
