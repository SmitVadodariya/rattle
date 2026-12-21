
typedef __UINT8_TYPE__ u8;
typedef __INT32_TYPE__ i32;
typedef __UINT64_TYPE__ u64;
typedef unsigned __int128 u128;
typedef __int128 i128;
_Static_assert(sizeof(void*)==4,"only wasm32 this round");
_Static_assert(sizeof(u128)==16 && _Alignof(u128)==16,"Wasm Basic C ABI int128");
static __attribute__((unused,noreturn)) void trap(void){__builtin_trap();}
static __attribute__((unused)) void ready(u8 flag){if(!flag)trap();}
u8 source_sign(i128 v0) {
u8 live0=1;
u8 v1;
u8 live1 __attribute__((unused))=0;
i128 v2;
u8 live2 __attribute__((unused))=0;
i128 v3;
u8 live3 __attribute__((unused))=0;
u8 v4;
u8 live4 __attribute__((unused))=0;
i128 v5;
u8 live5 __attribute__((unused))=0;
u8 v6;
u8 live6 __attribute__((unused))=0;
v3=((i128)((((u128)0x8000000000000000ull)<<64) | (u128)0x0ull)); live3=1u;
v4=((ready(live0), v0) >= (ready(live3), v3)); live4=1u;
if ((ready(live4), v4)) {
} else {
goto end1;
}
v5=((i128)((((u128)0xffffffffffffffffull)<<64) | (u128)0xffffffffffffffffull)); live5=1u;
v6=((ready(live0), v0) <= (ready(live5), v5)); live6=1u;
if ((ready(live6), v6)) {
} else {
goto end1;
}
v1=((u8)0x1ull); live1=1u;
goto end0;
end1: ;
v2=(ready(live0), v0); live2=1u;
u128 sw2=(u128)(ready(live2), v2);
if (sw2 == ((u128)((((u128)0x0ull)<<64) | (u128)0x0ull))) {
v1=((u8)0x0ull); live1=1u;
goto end0;
} else {
v1=((u8)0x2ull); live1=1u;
goto end0;
}
end0: ;
return (ready(live1), v1);
trap();
}
