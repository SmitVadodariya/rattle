#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/uio.h>
extern uint64_t typed_subtract(uint64_t,uint64_t);
extern uint8_t rattle_sub_root(void);
#if !defined(__aarch64__)
long rv64_linux_report(const uint8_t *p,size_t n){struct iovec i={(void*)p,n};return pwritev2(2,&i,1,-1,0);}
__attribute__((noreturn)) void rv64_linux_panic_abort(void){__builtin_trap();}
__attribute__((noreturn)) void rv64_panic_refuse(void){_exit(125);}
int64_t write_linux_stdout_boundary(uint64_t fd,uint64_t begin,uint64_t len) {
    ssize_t r=write((int)fd,(const void*)(uintptr_t)begin,(size_t)len);return r<0?-errno:r;
}
#endif
int main(int argc,char **argv){
    if(argc==2 && !strcmp(argv[1],"--original-root"))return rattle_sub_root();
    uint64_t v[2];
    if(argc!=3)return 126;
    for(unsigned i=0;i<2;i++){
        const char *s=argv[i+1];if(!*s||strspn(s,"0123456789abcdef")!=strlen(s))return 126;
        char *end=NULL;errno=0;v[i]=strtoull(s,&end,16);if(errno||*end)return 126;
    }
    printf("%016" PRIx64 "\n",typed_subtract(v[0],v[1]));return 0;
}
