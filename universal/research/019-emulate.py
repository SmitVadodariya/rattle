"""Run the exact report 018 function words under QEMU Linux user mode.
Requires Node, GNU cross-binutils and qemu-user. No target C library needed.
"""
import json, pathlib, subprocess, tempfile, shutil
HERE = pathlib.Path(__file__).resolve().parent
words = json.loads(subprocess.check_output(['node','-p',
    "JSON.stringify(require('./018-abi.cjs'))"], cwd=HERE))
# Eight register arguments plus one stack argument. Return 8 result bytes.
callers = {
'arm': ('aarch64', """
 sub sp,sp,#16
 mov x9,#9
 str x9,[sp]
 mov x19,#91
 mov x20,sp
 mov x0,#{n}
 mov x1,#2
 mov x2,#3
 mov x3,#4
 mov x4,#5
 mov x5,#6
 mov x6,#7
 mov x7,#8
 bl fixture
 cmp sp,x20
 b.ne fail
 cmp x19,#91
 b.ne fail
 str x0,[sp]
 mov x1,sp
 mov x0,#1
 mov x2,#8
 mov x8,#64
 svc #0
 mov x0,#0
 b exit
fail: mov x0,#1
exit: mov x8,#93
 svc #0
"""),
'rv': ('riscv64', """
 .option norvc
 addi sp,sp,-16
 li t0,9
 sd t0,0(sp)
 li s0,91
 mv s1,sp
 li a0,{n}
 li a1,2
 li a2,3
 li a3,4
 li a4,5
 li a5,6
 li a6,7
 li a7,8
 jal ra,fixture
 bne s1,sp,fail
 li t0,91
 bne s0,t0,fail
 sd a0,0(sp)
 mv a1,sp
 li a0,1
 li a2,8
 li a7,64
 ecall
 li a0,0
 j exit
fail: li a0,1
exit: li a7,93
 ecall
""")}
def source(key,n):
    return '.text\n.global _start\n_start:\n'+callers[key][1].format(n=n)+'fixture:\n'+''.join(
        f' .word 0x{word:08x}\n' for word in words[key])
def archive(stem, files):
    import os
    from pathlib import Path
    if os.environ.get('GITHUB_ACTIONS') == 'true':
        folder = Path('evidence') / stem
        folder.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (folder / name).write_bytes(data)


if __name__=='__main__':
    with tempfile.TemporaryDirectory() as tmp:
        for key,(arch,_) in callers.items():
            prefix=arch+'-linux-gnu-'
            for tool in (prefix+'as',prefix+'ld','qemu-'+arch):
                if not shutil.which(tool): raise SystemExit('Missing '+tool)
            for n in (0,1,2,7,31,64):
                subprocess.run([prefix+'as','-o','test.o','-'],input=source(key,n).encode(),cwd=tmp,check=True)
                subprocess.run([prefix+'ld','-static','-o','test','test.o'],cwd=tmp,check=True)
                stem = f'019-{arch}-{n}'
                expected = (44+n*(n+1)//2).to_bytes(8,'little')
                archive(stem, {'fixture.s': source(key,n).encode(),
                               'fixture.elf': pathlib.Path(tmp,'test').read_bytes(),
                               'expected.bin': expected})
                out=subprocess.check_output(['qemu-'+arch,'./test'],cwd=tmp,timeout=5)
                archive(stem, {'actual.bin': out})
                if out!=expected: raise ValueError((arch,n,out))
            print(arch,'6 recursive ABI checks passed')
