#!/usr/bin/env python3
"""M1: check one real private two-u32 record and lower only proven fixed projections."""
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
        require(signed or n>=0,"negative section length")
def vec(x):return leb(len(x))+x
def sec(i,x):return [i,*vec(x)]
def i32(n):return [0x41,*leb(n if n<1<<31 else n-(1<<32),True)]
def check_emit(raw):
    require(0<len(raw)<=8192 and raw.endswith(b"\n") and re.fullmatch(rb"[\x09\x0a\x20-\x7e]+",raw),"bad typed witness encoding")
    t=raw.decode("ascii").splitlines()
    require(len(t)==14 and t[-2]=="total_statements=10","not the bounded one-region MIR shape")
    h=re.fullmatch(r"entry=storagefixture::slots\titem=1220786138616891634\tparameters=\[Int\(U32\), Int\(U32\)\]\tresult=Int\(U32\)\tvariables=\[(.*)\]\tforeign=0",t[0])
    require(h,"unsupported entry identity, ABI, or foreign metadata")
    types=["Int(U32)","Int(U32)"]+h[1].split(", ")
    require(len(types)<=64,"too many locals")
    require(t[1]=="type_terms=[Named(ItemId { hash: 4505546818033808573 }, [])]\ttype_parameter_count=0\tentry=Start","storage type is not the actual private named record")
    require(t[-1]=="private_record_id=4505546818033808573\tdefinition=Type(TypeDefinition { generics: Generics { parameter_count: 0, terms: [] }, variants: [[Int(U32), Int(U32)]], repr: Repr { orders: [], discriminants: [], tag: None, align: 1, valid: None }, hides_niche: false })","record variant/type/layout does not match")
    root=re.fullmatch(r"0:WithStorage\((\d{1,2}),Term\(0\)\)",t[2])
    require(root,"missing single known root storage")
    def typed(n,k): require(2<=n<len(types) and types[n]==k,"wrong declared local type");return n
    owner=typed(int(root[1]),"NonNull")
    # Alias map exists only during the lexical WithStorage depth. It is not
    # representable as an ABI value and cannot be returned.
    aliases={owner:owner}
    record_values={}
    scalars={0,1}
    initialized=set()
    steps=[]
    code=[1,*leb(len(types)-2),0x7f]
    text_atom=r"(Copy\(\d{1,2}\)|Constant\(Int\(U32\), \d{1,10}\))"
    def scalar(text):
        c=re.fullmatch(r"Copy\((\d{1,2})\)",text)
        if c:
            n=int(c[1]);require(n in scalars and types[n]=="Int(U32)","scalar undefined or pointer used")
            return [0x20,*leb(n)]
        c=re.fullmatch(r"Constant\(Int\(U32\), (\d{1,10})\)",text)
        require(c and int(c[1])<=0xffffffff,"non-u32 operand")
        return i32(int(c[1]))
    place=r"Place \{ pointer: Copy\((\d{1,2})\), ty: Term\(0\), projections: \[(|Field\((\d{1,2}), (\d{1,2})\))\] \}"
    def address(alias, projection, variant, field):
        require(aliases.get(int(alias))==owner,"unknown or foreign root")
        if not projection:return None
        require(variant=="0" and field in ("0","1"),"field lies outside the two-u32 root")
        # Private target object begins at zero. Exactly two consecutive u32
        # fields at canonical offsets 0 and 4, with no host ABI exposure.
        off=4*int(field)
        require(off%4==0 and off+4<=8,"unaligned or out-of-bounds place")
        return off
    def st(off,v):
        code.extend([*i32(off),*v,0x36,2,0])
        initialized.add(off)
    for line in t[3:-3]:
        require(line.startswith("1:"),"operation outside the one active lifetime")
        b=line[2:]
        if a:=re.fullmatch(r"Assign\((\d{1,2}), Construct\(Term\(0\), 0, \[(Copy\([01]\)), (Copy\([01]\))\]\)\)",b):
            n=typed(int(a[1]),"Term(0)")
            require(n not in record_values and a[2]!=a[3],"unexpected aggregate definition")
            record_values[n]=[scalar(a[2]),scalar(a[3])]
        elif a:=re.fullmatch(r"Assign\((\d{1,2}), AddressOf\("+place+r"\)\)",b):
            n=typed(int(a[1]),"NonNull")
            require(n not in aliases and address(*a.groups()[1:]) is None,"only whole rooted private aliases allowed")
            aliases[n]=owner
        elif a:=re.fullmatch(r"Store\("+place+r", "+text_atom+r"\)",b):
            off=address(*a.groups()[:4])
            v=a[5]
            if off is None:
                ptr=re.fullmatch(r"Copy\((\d{1,2})\)",v)
                require(not initialized and ptr and int(ptr[1]) in record_values,"not the unique whole record initialization")
                for offset,value in zip((0,4),record_values[int(ptr[1])]):st(offset,value)
                steps.append("init field0 field1")
            else:
                require(initialized=={0,4},"field write before whole record initialization")
                st(off,scalar(v))
                steps.append(f"store {off}")
        elif a:=re.fullmatch(r"Assign\((\d{1,2}), Load\("+place+r"\)\)",b):
            dest=typed(int(a[1]),"Int(U32)")
            off=address(*a.groups()[1:])
            require(off in initialized,"load before initialization or invalid aggregate dereference")
            code.extend([*i32(off),0x28,2,0,0x21,*leb(dest)])
            scalars.add(dest);steps.append(f"load {off}")
        elif a:=re.fullmatch(r"Assign\((\d{1,2}), Binary\((BitXor|BitAnd), Int\(U32\), "+text_atom+r", "+text_atom+r"\)\)",b):
            n=typed(int(a[1]),"Int(U32)")
            code.extend([*scalar(a[3]),*scalar(a[4]),0x73 if a[2]=="BitXor" else 0x71,0x21,*leb(n)])
            scalars.add(n)
        else:raise ValueError("unsupported call, pointer arithmetic, or storage effect")
    ret=re.fullmatch(r"0:Return\(Copy\((\d{1,2})\)\)",t[-3])
    require(ret,"only a typed u32 can leave this lifetime")
    code.extend([*scalar(f"Copy({ret[1]})"),0x0b])
    require(steps==["init field0 field1","store 0","load 0","load 4"],"memory access profile is not the admitted lifetime")
    # Internal memory is exactly one WebAssembly page min=max. No imports,
    # memory export, memory.grow, calls, or reentrancy into the single frame.
    body=sec(10,[1,*vec(code)])
    wasm=bytes([0,97,115,109,1,0,0,0,
      *sec(1,[1,0x60,2,0x7f,0x7f,1,0x7f]),*sec(3,[1,0]),*sec(5,[1,1,1,1]),
      *sec(7,[1,5,*b"slots",0,0]),*body])
    return wasm,{"accesses":steps,"root_local":owner,"lifetime_depth":1,"aliases":sorted(aliases),"frame_bytes":8,
                 "field_offsets":[0,4],"loads":2,"stores":3,"private_memory_pages":1,"escapes":False}
if __name__=="__main__":
    src,dst,trace=map(Path,sys.argv[1:])
    wasm,e=check_emit(src.read_bytes())
    with dst.open("xb") as w:w.write(wasm)
    with trace.open("x",encoding="ascii") as t:json.dump(e,t,indent=2,sort_keys=True)
