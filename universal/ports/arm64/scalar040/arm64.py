#!/usr/bin/env python3
"""Static instruction selection for the three sealed K9/K10/L2 scalar assembler streams.
Maps those already generated integer operations to AAPCS64, not a generic RV emulator.
Never accepts a program image as input.
"""
from pathlib import Path
import re,sys

def lower(text):
    registers={'ra':'x30','sp':'sp','zero':'xzr',**{'t'+str(i):'x'+str(9+i) for i in range(3)},**{'a'+str(i):'x'+str(i) for i in range(4)}}
    def X(n):return registers[n]
    def W(n):return 'wzr' if n=='zero' else 'w'+X(n)[1:]
    def label(n):
        if not re.fullmatch(r'[A-Za-z_.][A-Za-z_0-9.]*',n):raise ValueError(n)
        return n
    out=[]
    for line in text.splitlines():
        s=line.strip()
        if not s:continue
        if s.startswith(('.p2align ','.globl ','.global ','.type ','.size ','.section ')) or s=='.text' or s.endswith(':'):
            out.append(s.replace('@function','%function').replace('@progbits','%progbits'));continue
        op,_,rest=s.partition(' ')
        a=[v.strip() for v in rest.split(',')]
        if op in ('ld','lwu','sd','sw'):
            m=re.fullmatch(r'(\d+)\((\w+)\)',a[1]);off,base=m.groups()
            out.append(f"{'ldr' if op in ('ld','lwu') else 'str'} {(W if op in ('sw','lwu') else X)(a[0])}, [{X(base)}, #{int(off)}]")
        elif op=='addi':
            i=int(a[2]);out.append(f"{'add' if i>=0 else 'sub'} {X(a[0])}, {X(a[1])}, #{abs(i)}")
        elif op in ('add','xor'):out.append(f"{'add' if op=='add' else 'eor'} {X(a[0])}, {X(a[1])}, {X(a[2])}")
        elif op in ('addw','mulw'):
            out+= [f"{'add' if op=='addw' else 'mul'} {W(a[0])}, {W(a[1])}, {W(a[2])}",f"sxtw {X(a[0])}, {W(a[0])}"]
        elif op=='sltu':out += [f"cmp {X(a[1])}, {X(a[2])}",f"cset {X(a[0])}, lo"]
        elif op=='seqz':out += [f"cmp {X(a[1])}, #0",f"cset {X(a[0])}, eq"]
        elif op in ('slli','xori'):out.append(f"{'lsl' if op=='slli' else 'eor'} {X(a[0])}, {X(a[1])}, #{int(a[2])}")
        elif op=='mv':out.append(f'mov {X(a[0])}, {X(a[1])}')
        elif op=='li':out.append(f'mov {X(a[0])}, #{int(a[1])}')
        elif op=='sext.w':out.append(f'sxtw {X(a[0])}, {W(a[1])}')
        elif op=='beqz':out.append(f'cbz {X(a[0])}, {label(a[1])}')
        elif op=='j':out.append('b '+label(a[0]))
        elif op=='call':out.append('bl '+label(a[0]))
        elif op=='jal' and a[0]=='ra':out.append('bl '+label(a[1]))
        elif op=='ret' and not rest:out.append('ret')
        elif op=='unimp' and not rest:out.append('brk #0')
        else:raise ValueError('unsupported generated instruction: '+s)
    return '\n'.join(out)+'\n'

if __name__=='__main__':
    for p in sys.argv[1:]:
        path=Path(p);path.with_suffix('.aarch64.S').write_text(lower(path.read_text()))
