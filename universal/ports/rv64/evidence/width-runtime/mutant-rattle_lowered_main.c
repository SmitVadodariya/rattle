#include <stdint.h>
static __attribute__((noreturn)) void refuse(void){__builtin_trap();}
extern uint64_t original_leaf(uint64_t, uint8_t, uint64_t, uint32_t, uint64_t, uint8_t, uint64_t, uint32_t, uint64_t);
extern void rv64_stream_start(void);
extern uint32_t rv64_stream_leave(uint32_t);
extern uint64_t rv64_stream_state(void);
__attribute__((noinline,noclone)) uint8_t rattle_lowered_main(void){
uint8_t v0 __attribute__((unused));
uint8_t v1 __attribute__((unused));
uint8_t v2 __attribute__((unused));
uint64_t v3 __attribute__((unused));
uint8_t v4 __attribute__((unused));
const uint64_t* v5 __attribute__((unused));
const uint64_t* v6 __attribute__((unused));
uint32_t v8 __attribute__((unused));
uint8_t v9 __attribute__((unused));
const uint64_t* v10 __attribute__((unused));
const uint64_t* v11 __attribute__((unused));
const uint64_t* v12 __attribute__((unused));
rv64_stream_start();
#ifdef RATTLE_OBSERVE
if(rv64_stream_state()!=(1ULL<<48)) refuse();
#endif
v1=0;
v3=original_leaf(((uint64_t)0x8000000000000001ULL), ((uint8_t)0x81ULL), ((uint64_t)0x100000000000053ULL), ((uint32_t)0x80000001ULL), ((uint64_t)0x200000000000077ULL), ((uint8_t)0xffULL), ((uint64_t)0x300000000000079ULL), ((uint32_t)0xffffffffULL), ((uint64_t)0x400000000000056ULL));
v4=(v3)==(((uint64_t)0x8a00000000000199ULL));
if((v4!=0)!=0) refuse();
v2=((uint8_t)0x5bULL);
v0=(uint8_t)rv64_stream_leave(v2);
#ifdef RATTLE_OBSERVE
if(rv64_stream_state()!=0) refuse();
#endif
return v0;
}
