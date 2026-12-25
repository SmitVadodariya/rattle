/* Native Linux AArch64 version of the narrow report/abort ABI. The generated
 * architecture-independent C uses the old rv64_ label, not RV machine code. */
#include <asm/unistd.h>
#if !defined(__aarch64__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error native little-endian AArch64 required
#endif
.text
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
.global rv64_linux_panic_abort
.type rv64_linux_panic_abort,%function
rv64_linux_panic_abort:
 .inst 0
.size rv64_linux_panic_abort,.-rv64_linux_panic_abort
.global rv64_panic_refuse
.type rv64_panic_refuse,%function
rv64_panic_refuse:
 mov x0,#125
 mov x8,#__NR_exit_group
 svc #0
 brk #0
.size rv64_panic_refuse,.-rv64_panic_refuse
.global write_linux_stdout_boundary
.type write_linux_stdout_boundary,%function
write_linux_stdout_boundary:
 mov x8,#__NR_write
 svc #0
 ret
.size write_linux_stdout_boundary,.-write_linux_stdout_boundary
.section .note.GNU-stack,"",@progbits
