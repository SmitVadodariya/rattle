/* Linux AArch64 ABI only. Keep the original pwritev2 report syscall and source
 * lifecycle separate from ordinary stdout. No retry or fabricated report.
 * Existing generic source-lowering symbols retain their historical rv64 prefix. */
#include <asm/unistd.h>
#if !defined(__aarch64__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error native little-endian AArch64 required
#endif
.text
.p2align 2
.global _start
.type _start,%function
_start:
 mov x0,#13
 adr x1,.Lignore_pipe
 mov x2,#0
 mov x3,#8
 mov x8,#__NR_rt_sigaction
 svc #0
 cbnz x0,rv64_panic_refuse
 bl rattle_lowered_main
 mov x8,#__NR_exit_group
 svc #0
 b rv64_panic_refuse
.size _start,.-_start
.p2align 2
.global rv64_linux_report
.type rv64_linux_report,%function
rv64_linux_report:
 sub sp,sp,#16
 stp x0,x1,[sp]
 mov x0,#2
 mov x1,sp
 mov x2,#1
 mov x3,#-1
 mov x4,#-1
 mov x5,#0
 mov x8,#__NR_pwritev2
 svc #0
 add sp,sp,#16
 ret
.size rv64_linux_report,.-rv64_linux_report
.p2align 2
.global rv64_linux_panic_abort
.type rv64_linux_panic_abort,%function
rv64_linux_panic_abort:
 .inst 0
.size rv64_linux_panic_abort,.-rv64_linux_panic_abort
.p2align 2
.global rv64_panic_refuse
.type rv64_panic_refuse,%function
rv64_panic_refuse:
 brk #0
 b rv64_panic_refuse
.size rv64_panic_refuse,.-rv64_panic_refuse
.p2align 2
.global write_linux_stdout_boundary
.type write_linux_stdout_boundary,%function
write_linux_stdout_boundary:
 mov x8,#__NR_write
 svc #0
 ret
.size write_linux_stdout_boundary,.-write_linux_stdout_boundary
.section .rodata
.p2align 3
.Lignore_pipe:
 .quad 1,0,0,0
.section .note.GNU-stack,"",%progbits
