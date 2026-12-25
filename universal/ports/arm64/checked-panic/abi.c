/* Independently measure the target geometry. Linux syscall transport uses
the platform's native iovec; numeric widths and the ninth scalar argument
are separately observed at the actual generated main/leaf call. */
#include <stddef.h>
#include <stdint.h>
#include <sys/uio.h>
#include <stdio.h>
#if !defined(__aarch64__) || __BYTE_ORDER__ != __ORDER_LITTLE_ENDIAN__
#error native little-endian AArch64 required
#endif
_Static_assert(sizeof(void*)==8 && _Alignof(void*)==8 && sizeof(size_t)==8,"LP64 target");
_Static_assert(sizeof(uint8_t)==1 && sizeof(uint32_t)==4 && sizeof(uint64_t)==8,"typed widths");
_Static_assert(sizeof(struct iovec)==16 && offsetof(struct iovec,iov_base)==0 && offsetof(struct iovec,iov_len)==8,"syscall iovec");
int main(void){printf("pointer=%zu/%zu,size_t=%zu,iovec=%zu/%zu/%zu,scalar=%zu/%zu/%zu\n",sizeof(void*),_Alignof(void*),sizeof(size_t),sizeof(struct iovec),offsetof(struct iovec,iov_base),offsetof(struct iovec,iov_len),sizeof(uint8_t),sizeof(uint32_t),sizeof(uint64_t));}
