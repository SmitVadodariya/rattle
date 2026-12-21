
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
__attribute__((export_name("size"))) unsigned probe_size(void){return sizeof(R);}
__attribute__((export_name("alignment"))) unsigned probe_alignment(void){return _Alignof(R);}
__attribute__((export_name("field_0"))) unsigned probe_field_0(void){return __builtin_offsetof(R,f0);}
__attribute__((export_name("field_1"))) unsigned probe_field_1(void){return __builtin_offsetof(R,f1);}
