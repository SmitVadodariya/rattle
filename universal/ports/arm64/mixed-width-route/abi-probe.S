/* Deliberate AAPCS64 upper-bit stress: x1/x2 carry arbitrary upper bits.
 * Pass the original full register values to the actual narrow C function.
 * This is a test-only ABI caller, not a new typed program or ordinary source root. */
#if !defined(__aarch64__)
#error AArch64 only
#endif
.text
.p2align 2
.global route_width_probe
.type route_width_probe,%function
route_width_probe:
 stp x29,x30,[sp,#-16]!
 mov x29,sp
 bl original_route
 ldp x29,x30,[sp],#16
 ret
.size route_width_probe,.-route_width_probe
.section .note.GNU-stack,"",@progbits
