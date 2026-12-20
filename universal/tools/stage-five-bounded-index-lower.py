#!/usr/bin/env python3
"""K2: exact bounded dynamic projection, constrained to one real typed array."""
from pathlib import Path
import json
import re
import sys
from target_layout_context import LayoutContext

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

def lower(raw, geometry, k1, cache, collapsed=False):
    require(0<len(raw)<=8192 and raw.endswith(b"\n") and re.fullmatch(rb"[\x09\x0a\x20-\x7e]+",raw),"bad typed witness encoding")
    require(raw==TYPED_SHAPE.encode("ascii"),"not the eligible concrete guarded array witness")
    require(0<len(k1)<8192,"bad K1 transport")
    k=json.loads(k1)
    p=LayoutContext(geometry,cache,"wasm32-private")
    w=k["witnesses"].get(p.profile.name,{})
    require(w.get("namespace")==p.namespace and k.get("byte_exact_native_replay")==8,
            "wrong target for concrete projection")
    facts={n:[p.layout(n)["size"],p.layout(n)["align"]] for n in ("usize","NonNull","[u32;7]")}
    require(facts==w.get("actual_abi_probe") and facts["usize"]==[4,4] and facts["NonNull"]==[4,4],
            "wrong K1 word or pointer geometry")
    arr=p.layout("[u32;7]")
    size,align,stride,offsets=(arr[n] for n in ("size","align","stride","offsets"))
    require((size,align,stride,offsets)==(28,4,4,list(range(0,28,4))),"wrong K1 sized array geometry")
    text=raw.decode("ascii")
    bound=int(re.search(r"Binary\(Ge, Usize, Copy\(0\), Constant\(Usize, (\d+)\)\)",text)[1])
    constants=[int(v) for v in re.findall(r"Assign\(\d+, Binary\(BitXor, Int\(U32\), Copy\(1\), Constant\(Int\(U32\), (\d+)\)\)\)",text)]
    require(bound==len(constants)==len(offsets) and len(set(constants))==bound,"wrong root initialization or bound")
    require((bound-1)*stride+align==size and size<=65536,"finite extent proof failed")
    # Ge unsigned dominates all stores and load. On the accepted path idx<7,
    # hence multiply-by-four cannot wrap in memory32 and 4*idx + 4 <= 28.
    # Element address remains private; no pointer/local is returned. Mask
    # reserves the all-ones result for invalid indices, with no memory effects.
    code=[0,*get(0),*i32(bound),0x4f,0x04,0x40,*i32(0xffffffff),0x0f,0x0b]
    for offset,constant in zip(offsets,constants):
        code.extend([*i32(offset),*get(1),*i32(constant),0x73,0x36,2,0])
    code.extend([*(i32(0) if collapsed else [*get(0),*i32(2),0x74]),
                 0x28,2,0,*i32(2147483647),0x71,0x0b])
    wasm=bytes([0,97,115,109,1,0,0,0,*sec(1,[1,0x60,2,0x7f,0x7f,1,0x7f]),*sec(3,[1,0]),
      *sec(5,[1,1,1,1]),*sec(7,[1,3,*b"run",0,0]),*sec(10,[1,*vec(code)])])
    return wasm,{"target_namespace":p.namespace,"typed_statements":18,"points":bound,
      "typed_root":3,"element_pointer":21,"root_bytes":size,"alignment":align,"stride":stride,
      "dynamic":not collapsed,"rejection":4294967295,"rejection_before_any_access":True,
      "last_offset":offsets[-1],"private_memory_pages":[1,1],"imports":0,"calls":0}
TYPED_SHAPE="""entry=indexfixture::candidate::checked	item=7664936336700848985	parameters=[Usize, Int(U32)]	result=Int(U32)	variables=[Int(U32), NonNull, Bool, Int(U32), Int(U32), Int(U32), Int(U32), Int(U32), Int(U32), Int(U32), Term(2), Usize, Int(U32), NonNull, NonNull, Usize, Int(U32), Unit, RawPointer, NonNull, NonNull]	foreign=0
type_terms=[Type(Int(U32)), Const(7), Array(0, 1)]	type_parameter_count=0	entry=Start
0:WithStorage(3,Term(2))
1:Assign(4, Binary(Ge, Usize, Copy(0), Constant(Usize, 7)))
1:Cond(Copy(4))
1:Then
2:Return(Constant(Int(U32), 4294967295))
1:Else
1:EndCond
1:Assign(5, Binary(BitXor, Int(U32), Copy(1), Constant(Int(U32), 270544960)))
1:Assign(6, Binary(BitXor, Int(U32), Copy(1), Constant(Int(U32), 288576887)))
1:Assign(7, Binary(BitXor, Int(U32), Copy(1), Constant(Int(U32), 2007651788)))
1:Assign(8, Binary(BitXor, Int(U32), Copy(1), Constant(Int(U32), 19088743)))
1:Assign(9, Binary(BitXor, Int(U32), Copy(1), Constant(Int(U32), 1432778496)))
1:Assign(10, Binary(BitXor, Int(U32), Copy(1), Constant(Int(U32), 2779096485)))
1:Assign(11, Binary(BitXor, Int(U32), Copy(1), Constant(Int(U32), 3873885371)))
1:Assign(12, Construct(Term(2), 0, [Copy(5), Copy(6), Copy(7), Copy(8), Copy(9), Copy(10), Copy(11)]))
1:Store(Place { pointer: Copy(3), ty: Term(2), projections: [] }, Copy(12))
1:Assign(13, Operand(Copy(0)))
1:Assign(21, AddressOf(Place { pointer: Copy(3), ty: Term(2), projections: [Element(Copy(13))] }))
1:Assign(14, Load(Place { pointer: Copy(21), ty: Int(U32), projections: [] }))
1:Assign(2, Binary(BitAnd, Int(U32), Copy(14), Constant(Int(U32), 2147483647)))
0:EndStorage
0:Return(Copy(2))
total_statements=18
"""
if __name__=="__main__":
    args=sys.argv[1:];collapsed=False
    if len(args)==7:
        require(args.pop()=="--collapse-index","unknown sensitivity mode")
        collapsed=True
    src,geom,k1,cache,dst,trace=map(Path,args)
    wasm,e=lower(src.read_bytes(),geom.read_bytes(),k1.read_bytes(),cache,collapsed)
    with dst.open("xb") as f:f.write(wasm)
    with trace.open("x",encoding="ascii") as f:json.dump(e,f,indent=2,sort_keys=True)
