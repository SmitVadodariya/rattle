#if !defined(__aarch64__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__ || __SIZEOF_POINTER__ != 8
#error "Needs native Linux AArch64 little-endian LP64"
#endif
_Static_assert(sizeof(struct native_owner)==48 && _Alignof(struct native_owner)==8 &&
 __builtin_offsetof(struct native_owner,start)==0 && __builtin_offsetof(struct native_owner,end)==8 &&
 __builtin_offsetof(struct native_owner,slots)==16 && sizeof(((struct native_owner*)0)->slots[0])==4 &&
 sizeof(struct native_option)==8 && _Alignof(struct native_option)==4 &&
 __builtin_offsetof(struct native_option,tag)==0 && __builtin_offsetof(struct native_option,value)==4,
 "private target C carrier differs from K9/K10 offsets");
