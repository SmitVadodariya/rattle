typedef unsigned char u8;
typedef struct { u8 before; u8 first; u8 between; u8 second; u8 after; } geometry;
_Static_assert(sizeof(geometry)==5u && _Alignof(geometry)==1u,"byte record extent");
_Static_assert(__builtin_offsetof(geometry,before)==0u,"declared C field extent");
_Static_assert(__builtin_offsetof(geometry,first)==1u,"declared C field extent");
_Static_assert(__builtin_offsetof(geometry,between)==2u,"declared C field extent");
_Static_assert(__builtin_offsetof(geometry,second)==3u,"declared C field extent");
_Static_assert(__builtin_offsetof(geometry,after)==4u,"declared C field extent");
