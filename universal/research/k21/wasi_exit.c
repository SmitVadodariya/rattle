/* A WASI command's genuine exit status. No pointer or arithmetic imports. */
typedef __UINT8_TYPE__ u8;
typedef __UINT32_TYPE__ u32;
extern u8 rattle_lowered_main(void);
__attribute__((noreturn, import_module("wasi_snapshot_preview1"),import_name("proc_exit")))
extern void exit_program(u32 status);
void _start(void){exit_program(rattle_lowered_main());}
