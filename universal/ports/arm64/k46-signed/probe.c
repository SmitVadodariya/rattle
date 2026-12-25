/* Synthetic target-only narrow signed-register control. Original source untouched. */
#include <stdint.h>
#include "trace.h"
extern int16_t probe_clean(int8_t,int16_t),probe_dirty(int8_t,int16_t),probe_erase_sign(int8_t,int16_t);
static const struct {int8_t a;int16_t b;} samples[]={
 {-128,127},{-128,-128},{127,-128},{127,127},{-1,-1000},{1,1000},
 {0,-128},{0,127},{0,0},{127,-10922},{127,16383},{1,-10922},
 {-1,16382},{-2,16381},{-127,-127},{-64,63}
};
__attribute__((noinline,noclone,noipa)) uint8_t rattle_lowered_main(void){
 TRACE('S',0,0,0);
 for(unsigned i=0;i<sizeof(samples)/sizeof(samples[0]);++i){
  int8_t a=samples[i].a;int16_t b=samples[i].b;
  int32_t expected=a<b?3*(int32_t)a-2*(int32_t)b:5*(int32_t)a+3*(int32_t)b;
  if(expected<-32768||expected>32767)return 91;
  int16_t clean=probe_clean(a,b);
#ifdef NEGATIVE_ERASE_SIGN
  int16_t dirty=probe_erase_sign(a,b);
#else
  int16_t dirty=probe_dirty(a,b);
#endif
  TRACE('P',i,(uint64_t)(int64_t)clean,(uint64_t)(int64_t)dirty);
  if(clean!=expected||dirty!=expected){TRACE('R',95,0,0);return 95;}
 }
 TRACE('R',42,0,0);return 42;
}
