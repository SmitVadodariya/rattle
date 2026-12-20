#!/usr/bin/env python3
"""P1: guarded composition of one measured private record and bounded loop."""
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

def lower(raw, variant="canonical"):
    require(variant in {"canonical","shorter","moved"},"bad sensitivity variant")
    require(0<len(raw)<=8192 and raw.endswith(b"\n") and re.fullmatch(rb"[\x09\x0a\x20-\x7e]+",raw),"bad typed witness encoding")
    require(raw==TYPED_SHAPE.encode("ascii"),"not the eligible composed typed witness")
    require(not any("Copy(2)" in s or "Move(2)" in s for s in raw.decode("ascii").splitlines()[3:]),"dead static address referenced")
    # The type-definition, exact sole root l4 and sole non-escaping alias l5
    # are guarded by the witness. l10 constructs both u32 fields, so both are
    # initialized before every load. l16 is one scalar-only snapshot consumed
    # by exactly two ordered Extracts in the still-active lifetime.
    # No address-valued local is materialized. The only target addresses are
    # static aligned offsets in an unexported page. The l3 scalar is the sole
    # value leaving the lifetime; repeat entry always resets both fields.
    offsets=[0,4]
    def load(field,dest):return [*i32(offsets[field]),0x28,2,0,*set_(dest)]
    def store(field,src):return [*i32(offsets[field]),*get(src),0x36,2,0]
    bound=4 if variant=="shorter" else 5
    written=1 if variant=="moved" else 0
    code=[1,14,0x7f,
          *store(0,0),*store(1,1),
          *i32(0),*set_(6),*load(0,7),
          0x02,0x40, # block targeted by MIR Exit(1)
          0x03,0x40, # loop backedge
          *get(6),*i32(bound),0x49,*set_(11),*get(11),0x45,0x0d,1,
          *get(6),*set_(12),
          0x02,0x40, # end_switch
          0x02,0x40, # default landing
          0x02,0x40, # case 1 landing
          0x02,0x40, # case 0 landing
          *get(12),0x0e,2,0,1,2,
          0x0b,
          *get(7),*set_(13),*load(1,14),*get(13),*get(14),0x73,*set_(7),0x0c,2,
          0x0b,
          *get(7),*i32(2147483647),0x71,*set_(7),0x0c,1,
          0x0b,
          *get(7),*get(6),0x73,*set_(7),
          0x0b,
          # Strict unsigned +1 is justified by the exclusive bound of five.
          *get(6),*i32(1),0x6a,*set_(6),0x0c,0,
          0x0b,0x0b,
          *get(7),*set_(15),*store(written,15),
          # Load l16 and extract its two fields in-place: uninterrupted scalar
          # loads, no calls, stores, aliases or escapes between these extracts.
          *load(0,8),*load(1,9),*get(8),*get(9),0x73,*set_(3),
          *get(3),0x0b]
    wasm=bytes([0,97,115,109,1,0,0,0,
        *sec(1,[1,0x60,2,0x7f,0x7f,1,0x7f]),*sec(3,[1,0]),*sec(5,[1,1,1,1]),
        *sec(7,[1,3,*b"run",0,0]),*sec(10,[1,*vec(code)])])
    return wasm,{"mir_entry":"composefixture::candidate::composed","typed_statements":27,
      "loop_bound":bound,"case_keys":[0,1],"default":True,"induction":[0,1],
      "exits":[1],"dead_static_erased":2,"imports":0,"private_memory_pages":[1,1],
      "root":4,"alias":5,"field_offsets":offsets,"calls":0,"post_loop_write":offsets[written],
      "sensitivity_only":variant!="canonical","variant":variant}

TYPED_SHAPE="""entry=composefixture::candidate::composed	item=13416583674746117428	parameters=[Int(U32), Int(U32)]	result=Int(U32)	variables=[NonNull, Int(U32), NonNull, NonNull, Int(U32), Int(U32), Int(U32), Int(U32), Term(0), Bool, Int(U32), Int(U32), Int(U32), Int(U32), Term(0), NonNull, NonNull, Usize, Int(U32), Unit, RawPointer, NonNull, NonNull]	foreign=0
type_terms=[Named(ItemId { hash: 10840769778596973116 }, [])]	type_parameter_count=0	entry=Start
0:Assign(2, StaticPointer(ItemId { hash: 2238762039347866213 }))
0:WithStorage(4,Term(0))
1:Assign(10, Construct(Term(0), 0, [Copy(0), Copy(1)]))
1:Store(Place { pointer: Copy(4), ty: Term(0), projections: [] }, Copy(10))
1:Assign(5, AddressOf(Place { pointer: Copy(4), ty: Term(0), projections: [] }))
1:Assign(6, Operand(Constant(Int(U32), 0)))
1:Assign(7, Load(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, 0)] }))
1:Block
2:Loop
3:Assign(11, Binary(Lt, Int(U32), Copy(6), Constant(Int(U32), 5)))
3:Cond(Copy(11))
3:Then
4:Assign(12, Operand(Copy(6)))
4:Switch(Copy(12))
4:Arm([0])
5:Assign(13, Operand(Copy(7)))
5:Assign(14, Load(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, 1)] }))
5:Assign(7, Binary(BitXor, Int(U32), Copy(13), Copy(14)))
4:Arm([1])
5:Assign(7, Binary(BitAnd, Int(U32), Copy(7), Constant(Int(U32), 2147483647)))
4:Default
5:Assign(7, Binary(BitXor, Int(U32), Copy(7), Copy(6)))
4:EndSwitch
4:Assign(6, Binary(Add(Strict), Int(U32), Copy(6), Constant(Int(U32), 1)))
3:Else
4:Exit(1)
3:EndCond
2:EndLoop
1:EndBlock
1:Assign(15, Operand(Copy(7)))
1:Store(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, 0)] }, Copy(15))
1:Assign(16, Load(Place { pointer: Copy(4), ty: Term(0), projections: [] }))
1:Assign(8, Extract(Copy(16), 0, 0))
1:Assign(9, Extract(Copy(16), 0, 1))
1:Assign(3, Binary(BitXor, Int(U32), Copy(8), Copy(9)))
0:EndStorage
0:Return(Copy(3))
total_statements=27
private_record_id=10840769778596973116	definition=Type(TypeDefinition { generics: Generics { parameter_count: 0, terms: [] }, variants: [[Int(U32), Int(U32)]], repr: Repr { orders: [], discriminants: [], tag: None, align: 1, valid: None }, hides_niche: false })
"""
if __name__=="__main__":
    args=sys.argv[1:]
    variant="canonical"
    if len(args)==4:
        flag=args.pop()
        require(flag in ("--shorter","--moved"),"bad sensitivity flag")
        variant=flag[2:]
    src,dst,trace=map(Path,args)
    wasm,e=lower(src.read_bytes(),variant)
    with dst.open("xb") as f:f.write(wasm)
    with trace.open("x",encoding="ascii") as f:json.dump(e,f,indent=2,sort_keys=True)
