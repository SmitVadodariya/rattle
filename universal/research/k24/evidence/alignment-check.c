#define ALIGN 64u
/* Separately compiled to prevent replacing the alignment observation with a
 * constant derived from C's static pointer type. Only live compiler-generated
 * byte roots reach this observer in the actual program. */
typedef __UINT32_TYPE__ u32;
typedef __UINT8_TYPE__ u8;
typedef __UINTPTR_TYPE__ up;
u32 aligned_address(volatile u8 *value){
 up address=(up)value;
 if(address==0u || address%ALIGN!=0u)__builtin_trap();
 return (u32)address;
}
