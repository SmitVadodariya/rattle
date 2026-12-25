/* Deliberate narrow registers controls, not source language witnesses. */
.text
.p2align 2
.global probe_clean
.type probe_clean,%function
probe_clean:
 sxtb x0,w0
 uxth w1,w1
 b original_adjust
.size probe_clean,.-probe_clean
.global probe_dirty
.type probe_dirty,%function
probe_dirty:
 and x0,x0,#0xff
 and x1,x1,#0xffff
 mov x2,#-1
 bic x3,x2,#0xff
 bic x2,x2,#0xffff
 orr x0,x0,x3
 orr x1,x1,x2
 b original_adjust
.size probe_dirty,.-probe_dirty
.global probe_erase_sign
.type probe_erase_sign,%function
probe_erase_sign:
 and x0,x0,#0x7f
 and x1,x1,#0x7fff
 b original_adjust
.size probe_erase_sign,.-probe_erase_sign
.section .note.GNU-stack,"",%progbits
