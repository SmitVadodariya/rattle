.text
.p2align 2
.global _start
.type _start,%function
_start:
    bl rattle040_entry
    mov x8, #93
    svc #0
    brk #0
.size _start,.-_start

.global write_linux_stdout_boundary
.type write_linux_stdout_boundary,%function
write_linux_stdout_boundary:
    mov x8, #64
    svc #0
    ret
.size write_linux_stdout_boundary,.-write_linux_stdout_boundary
.section .note.GNU-stack,"",%progbits
