/* Deliberately corrupted separate target-only helper control, not a source root. */
#include <stdint.h>
#include "trace.h"
extern uint16_t original_sum(uint8_t,uint16_t);
extern void frame_assert_empty(void);
__attribute__((noinline,noclone,noipa)) uint8_t rattle_lowered_main(void){
 frame_assert_empty();TRACE('S',0,0,0);
#ifdef SHORT_CAP
 uint16_t v=original_sum(255,32895);
#else
 uint16_t v=original_sum(3,7);
#endif
 frame_assert_empty();TRACE('R',99,0,0);return v==0?98:99;
}
