#!/usr/bin/env python3
"""F1: guarded lowering of one measured typed Rattle loop/switch."""
from pathlib import Path
import json
import re
import sys

def require(ok, why):
    if not ok: raise ValueError(why)
def leb(n, signed=False):
    out=[]
    while True:
        low=n&127;n>>=7
        done=((n==0 and not low&64) or (n==-1 and bool(low&64))) if signed else n==0
        out.append(low if done else low|128)
        if done:return out
        require(signed or n>=0,"negative unsigned LEB")
def vec(x):return leb(len(x))+x
def sec(i,x):return [i,*vec(x)]
def i32(n):return [0x41,*leb(n if n<1<<31 else n-(1<<32),True)]
def get(n):return [0x20,*leb(n)]
def set_(n):return [0x21,*leb(n)]

def lower(raw, shorter=False):
    require(0<len(raw)<=8192 and raw.endswith(b"\n") and re.fullmatch(rb"[\x09\x0a\x20-\x7e]+",raw),"bad typed witness encoding")
    t=raw.decode("ascii").splitlines()
    require(t==TYPED_SHAPE.splitlines(),"not the eligible typed bounded loop/switch; changed types, static uses, bound, switch, or exit")
    require(not any("Copy(2)" in s or "Move(2)" in s for s in t[3:]),"dead static would escape")
    # IDs 4/5/6/7/3 are declared u32/u32/bool/u32/u32. Define l4/l5
    # before entering the loop; l6/l7 are freshly defined before their uses.
    # The only induction write is Strict +1, where 0 <= l4 < 5. It
    # therefore cannot trap and enters five times before exact block exit.
    # The non-null debug/source pointer in l2 has no uses and is erased.
    bound=4 if shorter else 5
    code=[1,6,0x7f, # enough scalar slots for IDs 2 through 7, inclusive
          *i32(0),*set_(4),*get(0),*set_(5),
          0x02,0x40, # outer block: Exit(1)
          0x03,0x40, # backedge label
          *get(4),*i32(bound),0x49,*set_(6),*get(6),0x45,0x0d,1,
          *get(4),*set_(7),
          0x02,0x40, # end_switch
          0x02,0x40, # default body follows
          0x02,0x40, # arm 1 body follows
          0x02,0x40, # arm 0 body follows
          *get(7),0x0e,2,0,1,2,
          0x0b,
          *get(5),*get(1),0x73,*set_(5),0x0c,2,
          0x0b,
          *get(5),*i32(2147483647),0x71,*set_(5),0x0c,1,
          0x0b,
          *get(5),*get(4),0x73,*set_(5),
          0x0b,
          *get(4),*i32(1),0x6a,*set_(4),0x0c,0,
          0x0b,0x0b,
          *get(5),*set_(3),*get(3),0x0b]
    wasm=bytes([0,97,115,109,1,0,0,0,
        *sec(1,[1,0x60,2,0x7f,0x7f,1,0x7f]),*sec(3,[1,0]),
        *sec(7,[1,3,*b"run",0,0]),*sec(10,[1,*vec(code)])])
    return wasm,{"mir_entry":"loopfixture::candidate::bounded","typed_statements":16,
      "loop_bound":bound,"case_keys":[0,1],"default":True,"induction":[0,1],
      "exits":[1],"dead_static_erased":2,"imports":0,"memory":0,
      "calls":0,"sensitivity_only":shorter}

TYPED_SHAPE="""entry=loopfixture::candidate::bounded	item=9898336480923271501	parameters=[Int(U32), Int(U32)]	result=Int(U32)	variables=[NonNull, Int(U32), Int(U32), Int(U32), Bool, Int(U32), NonNull, NonNull, Usize, Int(U32), Unit, RawPointer, NonNull, NonNull]	foreign=0
type_terms=[]	type_parameter_count=0	entry=Start
0:Assign(2, StaticPointer(ItemId { hash: 13434050303693273069 }))
0:Assign(4, Operand(Constant(Int(U32), 0)))
0:Assign(5, Operand(Copy(0)))
0:Block
1:Loop
2:Assign(6, Binary(Lt, Int(U32), Copy(4), Constant(Int(U32), 5)))
2:Cond(Copy(6))
2:Then
3:Assign(7, Operand(Copy(4)))
3:Switch(Copy(7))
3:Arm([0])
4:Assign(5, Binary(BitXor, Int(U32), Copy(5), Copy(1)))
3:Arm([1])
4:Assign(5, Binary(BitAnd, Int(U32), Copy(5), Constant(Int(U32), 2147483647)))
3:Default
4:Assign(5, Binary(BitXor, Int(U32), Copy(5), Copy(4)))
3:EndSwitch
3:Assign(4, Binary(Add(Strict), Int(U32), Copy(4), Constant(Int(U32), 1)))
2:Else
3:Exit(1)
2:EndCond
1:EndLoop
0:EndBlock
0:Assign(3, Operand(Copy(5)))
0:Return(Copy(3))
total_statements=16
"""
if __name__=="__main__":
    args=sys.argv[1:]
    shorter=len(args)==4 and args.pop()=="--shorter"
    src,dst,trace=map(Path,args)
    wasm,e=lower(src.read_bytes(),shorter)
    with dst.open("xb") as w:w.write(wasm)
    with trace.open("x",encoding="ascii") as w:json.dump(e,w,indent=2,sort_keys=True)
