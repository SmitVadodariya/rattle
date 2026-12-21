/* Experimental WASM32 bind for one Rattle Linux raw syscall declaration.
 * Link only in an explicit preview1 host target. No formatter, std buffering,
 * retries or errno swallowing belongs here. Addresses are unsigned Wasm32.
 */
typedef __UINT32_TYPE__ u32;
typedef __INT32_TYPE__ i32;
typedef __UINT64_TYPE__ u64;
struct ciovec { u32 ptr, len; };
_Static_assert(sizeof(struct ciovec)==8, "WASI preview1 ciovec");

__attribute__((import_module("wasi_snapshot_preview1"), import_name("fd_write")))
extern u32 preview1_fd_write(u32 fd, const struct ciovec *p, u32 n, u32 *written);

__attribute__((export_name("write_linux_stdout_boundary")))
i32 write_linux_stdout_boundary(u32 fd, u32 start, u32 len) {
    if (fd!=1 && fd!=2) return -9; /* only opt-in stdout and stderr */
    if (len>0x7fffffffU) return -22;
    u64 bytes=((u64)__builtin_wasm_memory_size(0))<<16;
    if (len!=0 && (start==0 || (u64)start+len>bytes)) return -14;
    struct ciovec vec={len==0?1:start,len}; /* same empty-span sentinel as Rattle io::start_for */
    u32 written=0xffffffffU;
    u32 rc=preview1_fd_write(fd,&vec,1,&written);
    switch(rc) {
    case 0:
        if (written>len) __builtin_trap(); /* rogue/impossible host count */
        return (i32)written; /* including zero or a short write */
    /* Explicit Preview 1 to Linux mapping for this studied stdout surface. */
    case 6: return -11; /* AGAIN -> EAGAIN */
    case 8: return -9;  /* BADF -> EBADF */
    case 21:return -14; /* FAULT -> EFAULT */
    case 27:return -4;  /* INTR -> EINTR */
    case 28:return -22; /* INVAL -> EINVAL */
    case 29:return -5;  /* IO -> EIO */
    case 51:return -28; /* NOSPC -> ENOSPC */
    case 64:return -32; /* PIPE -> EPIPE */
    default:__builtin_trap(); /* Do not invent error equivalence on an unknown state. */
    }
}
