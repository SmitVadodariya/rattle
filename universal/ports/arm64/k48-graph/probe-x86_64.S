.text
.globl probe_clean
.type probe_clean,@function
probe_clean:
 movsbq %dil,%rdi
 movzwl %si,%esi
 jmp original_adjust
.size probe_clean,.-probe_clean
.globl probe_dirty
.type probe_dirty,@function
probe_dirty:
 movzbl %dil,%edi
 movzwl %si,%esi
 orq $-256,%rdi
 orq $-65536,%rsi
 jmp original_adjust
.size probe_dirty,.-probe_dirty
.globl probe_erase_sign
.type probe_erase_sign,@function
probe_erase_sign:
 andq $127,%rdi
 andq $32767,%rsi
 jmp original_adjust
.size probe_erase_sign,.-probe_erase_sign
.section .note.GNU-stack,"",@progbits
