#!/usr/bin/env python3
"""L1: one statically resolved and pinned pure u32 wrapping-add leaf."""
from pathlib import Path
import re
import sys

def require(ok, why):
    if not ok: raise ValueError(why)

def typed(raw, symbol):
    require(0<len(raw)<=4096 and raw.endswith(b"\n") and re.fullmatch(rb"[\x0a\x20-\x7e]+",raw),"invalid MIR receipt")
    t=raw.decode("ascii").splitlines()
    require(len(t)>=5 and t[0]==f"L1 symbol: {symbol}","symbol is outside allowlist")
    ident=re.fullmatch(r"Static item ID: ([1-9][0-9]{0,19})",t[1])
    require(ident and int(ident[1])<2**64,"invalid item ID")
    types=re.fullmatch(r"parameters=\[Int\(U32\), Int\(U32\)\] result=Int\(U32\) variables=\[(.*)\] entry=Start",t[2])
    require(types,"unsupported ABI signature")
    locals_=types[1].split(", ")
    require(1<=len(locals_)<=64,"invalid typed local bounds")
    return int(ident[1]),["Int(U32)","Int(U32)",*locals_],t[3:]

def accepts(caller, leaf, original):
    # These exact full names and item IDs were resolved from the provider-pinned
    # compiler MIR, not recovered from source text or guessed from a symbol name.
    add,leaf_types,cal=typed(leaf,"core::num::unsigned::arithmetic::impl-u32::wrapping_add")
    require(add==9782134879525959944,"not the resolved wrapping_add ItemId")
    require(len(cal)==2,"leaf has unapproved side effects or control flow")
    calc=re.fullmatch(r"0:Assign\((\d{1,2}), Binary\(Add\(Wrapping\), Int\(U32\), Copy\(0\), Copy\(1\)\)\)",cal[0])
    require(calc,"not one direct typed wrapping addition")
    n=int(calc[1])
    require(2<=n<len(leaf_types) and leaf_types[n]=="Int(U32)" and cal[1]==f"0:Return(Copy({n}))","non-leaf result")
    _,_,orig=typed(original,"scalar040::scalar")
    calls=[int(m[1]) for line in orig if (m:=re.fullmatch(r"0:Call\(\d+, Function\(ItemId \{ hash: (\d+) \}, \[\]\), \[Copy\(\d+\), Copy\(\d+\)\]\)",line))]
    require(calls==[9782134879525959944,11887117572019382255] and orig==[
        "0:Call(3, Function(ItemId { hash: 9782134879525959944 }, []), [Copy(0), Copy(1)])",
        "0:Call(2, Function(ItemId { hash: 11887117572019382255 }, []), [Copy(3), Copy(1)])",
        "0:Return(Copy(2))",
    ],"original 040 call provenance mismatch")
    _,types,body=typed(caller,"onecall::call_one")
    hit=re.fullmatch(r"0:Call\((\d{1,2}), Function\(ItemId \{ hash: ([0-9]+) \}, \[\]\), \[Copy\(0\), Copy\(1\)\]\)",body[0])
    require(hit and int(hit[2])==add,"unresolved, generic, nonapproved or wrong-ABI call")
    dst=int(hit[1])
    require(2<=dst<len(types) and types[dst]=="Int(U32)","call result is not the approved u32")
    # A type-checked direct copy of a return slot may be retained by the front end.
    if len(body)==3:
        cp=re.fullmatch(r"0:Assign\((\d{1,2}), Operand\(Copy\("+str(dst)+r"\)\)\)",body[1])
        require(cp,"post-call operation outside direct return profile")
        dst=int(cp[1]);require(2<=dst<len(types) and types[dst]=="Int(U32)","bad copy result type")
    require(len(body) in (2,3) and body[-1]==f"0:Return(Copy({dst}))","not the approved caller return")
    return add

def leb(n):
    require(0<=n<1<<31,"out-of-range WASM section length")
    result=[]
    while n>=128:
        result.append(n&127|128);n>>=7
    return [*result,n]
def vec(seq):return [*leb(len(seq)),*seq]
def section(i,seq):return [i,*vec(seq)]
def output(arch, add):
    require(add==9782134879525959944,"unexpected pure leaf")
    if arch=="wasm":
        # Internal leaf func index 0. Exported func index 1 must make a real direct call.
        leaf=[0,0x20,0,0x20,1,0x6a,0x0b]
        caller=[0,0x20,0,0x20,1,0x10,0,0x0b]
        return bytes([0,97,115,109,1,0,0,0,*section(1,[1,0x60,2,0x7f,0x7f,1,0x7f]),
          *section(3,[2,0,0]),*section(7,[1,6,*b"invoke",0,1]),*section(10,[2,*vec(leaf),*vec(caller)])])
    # The only callee that can be emitted writes the return register, never
    # the dedicated saved-link scratch register. No generic calling sequence,
    # indirect target, spill, memory, or call chain is supported.
    head=[".text",".p2align 2",".global l1_invoke",".type l1_invoke,%function","l1_invoke:"]
    body={
      "arm64": ["    mov x9, x30","    bl l1_add_leaf","    mov x30, x9","    ret"],
      "riscv64":["    mv t2, ra","    jal ra, l1_add_leaf","    mv ra, t2","    ret"],
    }
    tail=[".size l1_invoke, .-l1_invoke",".p2align 2",".type l1_add_leaf,%function","l1_add_leaf:"]
    targets={"arm64":"    add w0, w0, w1","riscv64":"    addw a0, a0, a1"}
    require(arch in body,"unsupported native target")
    return "\n".join([*head,*body[arch],*tail,targets[arch],"    ret",".size l1_add_leaf, .-l1_add_leaf",'.section .note.GNU-stack,"",%progbits',""]).encode("ascii")

if __name__=="__main__":
    arch,caller,leaf,original,dest=sys.argv[1:]
    add=accepts(*[Path(x).read_bytes() for x in [caller,leaf,original]])
    with Path(dest).open("xb") as f:f.write(output(arch,add))
