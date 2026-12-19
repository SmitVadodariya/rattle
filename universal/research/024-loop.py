"""Replay report 017 against two Linux user-mode emulators, including memory guards."""
from pathlib import Path
import re, struct, tempfile, subprocess as sp

here = Path(__file__).resolve().parent

def fixture(name):
    text = (here / name).read_text()
    words = re.search(r'const code=\[([0-9a-fx,]+)\]', text).group(1)
    return ''.join(f' .word {int(w,16):#x}\n' for w in words.split(','))

def build(arch):
    arm = arch == 'aarch64'
    asm = ['.text', '.global _start', '_start:']
    asm += ['ldr x20, =data'] if arm else ['.option norvc', '.option norelax', 'la s2,data']
    data, expected = bytearray(), bytearray()
    for n in range(257):
        for k in range(4):
            pad = 4*(n%2)
            stride = pad + n*4 + 16
            values = [((i+1)*0x9e3779b1+2**31)%2**32-2**31 if k==0 else
                      (-2**31 if k==1 else 2**31-1 if k==2 else (-1 if i%2 else 1))
                      for i in range(n)]
            raw = b'\xa5'*pad + struct.pack(f'<{n}i',*values)
            data.extend(raw+b'\xa5'*16)
            expected.extend(raw+struct.pack('<q',sum(values))+b'\xa5'*8)
            if arm:
                asm.extend([f'add x0,x20,#{pad}',f'mov x1,#{n}','mov x2,#0','bl sum',f'add x20,x20,#{stride}'])
            else:
                asm.extend([f'addi a1,s2,{pad}',f'li a2,{n}','li a0,0','jal ra,sum',f'addi s2,s2,{stride}'])
    if arm:
        asm.extend(['mov x0,#1','ldr x1,=data',f'ldr x2,={len(data)}','mov x8,#64','svc #0',
                    'mov x0,#0','mov x8,#93','svc #0','sum:',fixture('016-arm64-loop.cjs'),'ret','.ltorg'])
    else:
        asm.extend(['li a0,1','la a1,data',f'li a2,{len(data)}','li a7,64','ecall',
                    'li a0,0','li a7,93','ecall','sum:',fixture('017-cross-loop.cjs'),'ret'])
    asm.extend(['.data','.balign 16','data:', '.incbin "data.bin"',''])
    return '\n'.join(asm),data,expected

def archive(stem, files):
    import os
    from pathlib import Path
    if os.environ.get('GITHUB_ACTIONS') == 'true':
        folder = Path('evidence') / stem
        folder.mkdir(parents=True, exist_ok=True)
        for name, data in files.items():
            (folder / name).write_bytes(data)


if __name__=='__main__':
    for arch in ('aarch64','riscv64'):
        asm,data,expected=build(arch)
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp,'data.bin').write_bytes(data)
            prefix=arch+'-linux-gnu-'
            sp.run([prefix+'as','-o','loop.o','-'],input=asm.encode(),cwd=tmp,check=True)
            sp.run([prefix+'ld','-static','-o','loop','loop.o'],cwd=tmp,check=True)
            stem = f'024-{arch}'
            archive(stem, {'fixture.s': asm.encode(), 'data.bin': data,
                           'fixture.elf': Path(tmp,'loop').read_bytes(),
                           'expected.bin': expected})
            with Path(tmp,'out.bin').open('wb') as output:
                sp.run(['qemu-'+arch,'./loop'],cwd=tmp,timeout=15,stdout=output,check=True)
            out=Path(tmp,'out.bin').read_bytes()
            archive(stem, {'actual.bin': out})
            if out!=expected:
                pos=next((i for i,(x,y) in enumerate(zip(out,expected)) if x!=y),min(len(out),len(expected)))
                raise ValueError((arch,'first differing byte',pos,len(out)))
            print(arch,'1028 sums matched, including all',len(out),'bytes')
