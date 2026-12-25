/* Synthetic target-only mixed signed/unsigned narrow register control. */
#include <stdint.h>
#include "trace.h"
extern int16_t probe_clean(int8_t,uint16_t),probe_dirty(int8_t,uint16_t),probe_erase_sign(int8_t,uint16_t);
#ifndef PROBE_HIGH_U16
static const struct {int8_t a;uint16_t b;} samples[]={
 {-128,513},{-128,0},{127,0},{127,513},{1,6500},{-1,6500},
 {0,6553},{-128,6400},{127,6000},{-2,513},{2,513},{0,513},
 {1,0},{-1,0},{0,0},{-64,63}
};
#endif
__attribute__((noinline,noclone,noipa)) uint8_t rattle_lowered_main(void){
 TRACE('S',0,0,0);
#ifdef PROBE_HIGH_U16
#ifdef PROBE_HIGH_DIRTY
 (void)probe_dirty(1,40000);
#else
 (void)probe_clean(1,40000);
#endif
 TRACE('R',99,0,0);return 99;
#else
 for(unsigned i=0;i<sizeof(samples)/sizeof(samples[0]);++i){
  int8_t a=samples[i].a;uint16_t b=samples[i].b;
  int32_t mag=a<0?-(int32_t)a:a;int32_t leaf=mag<b?3*mag+5*(int32_t)b:7*mag+11*(int32_t)b;
  int32_t expected=a<0?2*(int32_t)a-leaf:leaf+3*(int32_t)a;
  if(leaf>32767||expected<-32768||expected>32767)return 91;
  int16_t clean=probe_clean(a,b);
#ifdef NEGATIVE_ERASE_SIGN
  int16_t dirty=probe_erase_sign(a,b);
#else
  int16_t dirty=probe_dirty(a,b);
#endif
  TRACE('P',i,(uint64_t)(int64_t)clean,(uint64_t)(int64_t)dirty);
  if(clean!=expected||dirty!=expected){TRACE('R',95,0,0);return 95;}
 }
 TRACE('R',51,0,0);return 51;
#endif
}
