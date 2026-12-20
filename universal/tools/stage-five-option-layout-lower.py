#!/usr/bin/env python3
"""J1: exact rooted Core Option<u32> private Wasm carrier, not an ABI."""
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

def lower(raw, geometry, fault=False):
    require(0<len(raw)<=8192 and raw.endswith(b"\n") and re.fullmatch(rb"[\x09\x0a\x20-\x7e]+",raw),"bad typed witness encoding")
    require(raw==TYPED_SHAPE.encode("ascii"),"not the eligible rooted Core Option witness")
    require(0<len(geometry)<=8192 and geometry.endswith(b"\n"),"missing measured reference geometry")
    expected={
      "authority=rattle-layout-engine\ttarget=x86_64-linux\tentry=scalar040::main",
      "layout=Option<u32>\tsize=8\talign=4\tniche_size=4\tniche_count=4294967294",
      "shape=Option<u32>\tvariants=2\ttag_offset=0\ttag_size=4\tuntagged=None",
      "variant=Option<u32>\tindex=0\tfields=0\ttag=Some(0)",
      "variant=Option<u32>\tindex=1\tfields=1\ttag=Some(1)",
      "field=Option<u32>\tvariant=1\tindex=0\toffset=Some(4)",
      "decode=Option<u32>\traw=256\tvariant=None",
    }
    lines=geometry.decode("ascii").splitlines()
    require(all(lines.count(e)==1 for e in expected),"inconsistent original 040 x64 Option geometry")
    # Independent target carrier choice: private Wasm memory, a little-endian
    # 32-bit tag and a four-byte payload. No pointer, reference or usize ABI
    # value crosses this function. The native layout is a reference witness,
    # not a general target selector. VariantAt's only admitted valid results
    # are zero and one, so its remapped local does not need 64-bit usize.
    # Exact witness implies one initializing store along every branch of the
    # condition, a single alias to the sole root, and payload load only inside
    # Some. WithStorage closes after the two cases produce a scalar result.
    tag_none=256 if fault else 0
    tag_some=257 if fault else 1
    code=[1,1,0x7f,
          *get(0),*i32(1),0x71,0x45,
          0x04,0x40,
          *i32(0),*i32(tag_some),0x36,2,0,
          *i32(4),*get(1),0x36,2,0,
          0x05,
          *i32(0),*i32(tag_none),0x36,2,0,
          0x0b,
          *i32(0),0x28,2,0,*set_(2),
          0x02,0x7f, # typed scalar result
          0x02,0x40, # invalid tag
          0x02,0x40, # Some
          0x02,0x40, # None
          *get(2),0x0e,2,0,1,2,
          0x0b,
          *i32(2654435769),0x0c,2,
          0x0b,
          *i32(4),0x28,2,0,*i32(2779096485),0x73,0x0c,1,
          0x0b,
          0x00, # exact default Unreachable, separate from both variants
          0x0b,0x0b]
    wasm=bytes([0,97,115,109,1,0,0,0,*sec(1,[1,0x60,2,0x7f,0x7f,1,0x7f]),
      *sec(3,[1,0]),*sec(5,[1,1,1,1]),*sec(7,[1,3,*b"run",0,0]),*sec(10,[1,*vec(code)])])
    return wasm,{"scope":"private Wasm u32/u32 carrier, no exposed data ABI","root":3,"alias":4,
      "typed_statements":17,"core_option_id":17723169604853152851,"tag_offset":0,"tag_bytes":4,
      "payload_offset":4,"payload_bytes":4,"payload_only_in_some":True,
      "invalid_tags_trap":True,"imports":0,"calls":0,"private_memory_pages":[1,1],"fault_injection":fault}
TYPED_SHAPE="""entry=optionfixture::choose	item=495839333386771104	parameters=[Int(U32), Int(U32)]	result=Int(U32)	variables=[Int(U32), NonNull, NonNull, Bool, Int(U32), Term(1), Term(1), NonNull, Int(U32), NonNull, NonNull, Usize, Int(U32), Unit, RawPointer, NonNull, NonNull]	foreign=0
type_terms=[Type(Int(U32)), Named(ItemId { hash: 17723169604853152851 }, [0])]	type_parameter_count=0	entry=Start
0:WithStorage(3,Term(1))
1:Assign(6, Binary(BitAnd, Int(U32), Copy(0), Constant(Int(U32), 1)))
1:Assign(5, Binary(Eq, Int(U32), Copy(6), Constant(Int(U32), 0)))
1:Cond(Copy(5))
1:Then
2:Assign(7, Construct(Term(1), 1, [Copy(1)]))
2:Store(Place { pointer: Copy(3), ty: Term(1), projections: [] }, Copy(7))
1:Else
2:Assign(8, Construct(Term(1), 0, []))
2:Store(Place { pointer: Copy(3), ty: Term(1), projections: [] }, Copy(8))
1:EndCond
1:Assign(4, AddressOf(Place { pointer: Copy(3), ty: Term(1), projections: [] }))
1:Assign(14, VariantAt(Place { pointer: Copy(4), ty: Term(1), projections: [] }))
1:Switch(Copy(14))
1:Arm([1])
2:Assign(9, AddressOf(Place { pointer: Copy(4), ty: Term(1), projections: [Field(1, 0)] }))
2:Assign(10, Load(Place { pointer: Copy(9), ty: Int(U32), projections: [] }))
2:Assign(2, Binary(BitXor, Int(U32), Copy(10), Constant(Int(U32), 2779096485)))
1:Arm([0])
2:Assign(2, Operand(Constant(Int(U32), 2654435769)))
1:Default
2:Unreachable
1:EndSwitch
0:EndStorage
0:Return(Copy(2))
total_statements=17
"""
if __name__=="__main__":
    args=sys.argv[1:]
    fault=False
    if len(args)==5:
        require(args.pop()=="--invalid-tags","unknown debug mode")
        fault=True
    src,geom,dst,trace=map(Path,args)
    wasm,e=lower(src.read_bytes(),geom.read_bytes(),fault)
    with dst.open("xb") as f:f.write(wasm)
    with trace.open("x",encoding="ascii") as f:json.dump(e,f,indent=2,sort_keys=True)
