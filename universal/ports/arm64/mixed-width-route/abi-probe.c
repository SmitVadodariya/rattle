#define _GNU_SOURCE
#include <errno.h>
#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>
#include <sys/uio.h>
extern uint64_t original_route(uint64_t,uint32_t,uint8_t);
extern uint64_t route_width_probe(uint64_t,uint64_t,uint64_t);
#if !defined(__aarch64__)
__attribute__((noinline,noclone)) uint64_t route_width_probe(uint64_t a,uint64_t b,uint64_t t){return original_route(a,(uint32_t)b,(uint8_t)t);}
long rv64_linux_report(const uint8_t *p,size_t n){struct iovec i={(void*)p,n};return pwritev2(2,&i,1,-1,0);}
__attribute__((noreturn)) void rv64_linux_panic_abort(void){__builtin_trap();}
__attribute__((noreturn)) void rv64_panic_refuse(void){_exit(125);}
#endif
int main(int argc,char **argv){
 uint64_t v[3];if(argc!=4)return 126;
 for(unsigned i=0;i<3;i++){
    const char *s=argv[i+1];if(!*s||strspn(s,"0123456789abcdef")!=strlen(s))return 126;
    char *end=NULL;errno=0;v[i]=strtoull(s,&end,16);if(errno||*end)return 126;
 }
 printf("%016" PRIx64 "\n",route_width_probe(v[0],v[1],v[2]));return 0;
}
