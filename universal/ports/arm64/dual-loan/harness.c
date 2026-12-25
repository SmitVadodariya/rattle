#include <stddef.h>
#include <stdint.h>
#include <stdio.h>
#include <inttypes.h>
#include <string.h>
#if !defined(__aarch64__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error requires a native little-endian AArch64 userspace
#endif
typedef struct { uint8_t tag, payload; } Opt;
typedef struct { uint64_t count; uintptr_t addrs[2]; uint16_t before[2]; } Trace;
_Static_assert(sizeof(void*)==8 && _Alignof(void*)==8,"LP64");
_Static_assert(sizeof(Opt)==2 && _Alignof(Opt)==1 && offsetof(Opt,tag)==0 && offsetof(Opt,payload)==1,"Option");
_Static_assert(sizeof(Trace)==32 && offsetof(Trace,addrs)==8 && offsetof(Trace,before)==24,"Trace");
extern Opt plain_target(Opt);
extern Opt observed_target(Opt,Trace*);
extern Opt arm64_abi_echo(Opt);
int main(int n,char **argv) {
 if(n>1 && !strcmp(argv[1],"geometry")) {
  printf("pointer=%zu/%zu option=%zu/%zu tag=%zu payload=%zu trace=%zu addrs=%zu before=%zu\n",sizeof(void*),_Alignof(void*),sizeof(Opt),_Alignof(Opt),offsetof(Opt,tag),offsetof(Opt,payload),sizeof(Trace),offsetof(Trace,addrs),offsetof(Trace,before));return 0;
 }
 for(int i=256;i>=0;i--) {
  Opt in={(uint8_t)(i!=0),(uint8_t)(i?i-1:0)}, echo=arm64_abi_echo(in), plain=plain_target(in);
  Trace t={0};Opt observed=observed_target(in,&t);
  printf("%d,%u,%u,%u,%u,%u,%u,%" PRIu64 ",%d,%u,%u\n",i,echo.tag,echo.payload,plain.tag,plain.payload,observed.tag,observed.payload,t.count,t.addrs[0]!=0 && t.addrs[0]==t.addrs[1],t.before[0],t.before[1]);
 }
 return ferror(stdout) ? 2:0;
}
