#!/usr/bin/env python3
"""L2: original 040 scalar, exactly two pinned straight-line u32 core leaves."""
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

def accepts(original, add_text, mul_text):
    def leaf(raw, name, op, known):
        item,types,body=typed(raw,f"core::num::unsigned::arithmetic::impl-u32::wrapping_{name}")
        require(item==known and len(body)==2,"unapproved core leaf identity or effects")
        operation=re.fullmatch(r"0:Assign\((\d{1,2}), Binary\("+op+r"\(Wrapping\), Int\(U32\), Copy\(0\), Copy\(1\)\)\)",body[0])
        require(operation,"core leaf not a direct wrapping primitive")
        dest=int(operation[1])
        require(2<=dest<len(types) and types[dest]=="Int(U32)" and body[1]==f"0:Return(Copy({dest}))","unapproved leaf result")
        return item
    add=leaf(add_text,"add","Add",9782134879525959944)
    mul=leaf(mul_text,"mul","Mul",11887117572019382255)
    caller,types,body=typed(original,"scalar040::scalar")
    require(caller==18040728046047335837 and len(body)==3,"only exact original scalar call shape allowed")
    pat=r"0:Call\((\d{1,2}), Function\(ItemId \{ hash: (\d+) \}, \[\]\), \[Copy\((\d{1,2})\), Copy\((\d{1,2})\)\]\)"
    a,b=[re.fullmatch(pat,line) for line in body[:2]]
    require(a and b,"unsupported call or generic arguments")
    x,callee0,l0,r0=map(int,a.groups())
    y,callee1,l1,r1=map(int,b.groups())
    require(callee0==add and callee1==mul and (l0,r0,l1,r1)==(0,1,x,1),"wrong static leaf or original call dataflow")
    require(2<=x<len(types) and 2<=y<len(types) and x!=y and types[x]==types[y]=="Int(U32)","call result type mismatch")
    require(body[2]==f"0:Return(Copy({y}))","return does not consume original mul result")
    return add,mul

def leb(n):
    require(0<=n<1<<31,"out-of-range WASM section length")
    result=[]
    while n>=128:
        result.append(n&127|128);n>>=7
    return [*result,n]
def vec(seq):return [*leb(len(seq)),*seq]
def section(i,seq):return [i,*vec(seq)]
def output(arch, origin):
    require(origin==(9782134879525959944,11887117572019382255),"unapproved pair of pure leaves")
    if arch=="wasm":
        # Three same-signature funcs: checked add, checked mul, original scalar caller.
        add=[0,0x20,0,0x20,1,0x6a,0x0b]
        mul=[0,0x20,0,0x20,1,0x6c,0x0b]
        caller=[0,0x20,0,0x20,1,0x10,0,0x20,1,0x10,1,0x0b]
        return bytes([0,97,115,109,1,0,0,0,*section(1,[1,0x60,2,0x7f,0x7f,1,0x7f]),
          *section(3,[3,0,0,0]),*section(7,[1,6,*b"scalar",0,2]),*section(10,[3,*vec(add),*vec(mul),*vec(caller)])])
    # Both allowlisted native leaves intentionally modify only the ABI result
    # register and return. They preserve original argument 2 and the saved-link
    # scratch register used by this tiny caller, so no spilling is needed.
    head=[".text",".p2align 2",".global l2_scalar",".type l2_scalar,%function","l2_scalar:"]
    caller={
      "arm64":["    mov x9, x30","    bl l2_add_leaf","    bl l2_mul_leaf","    mov x30, x9","    ret"],
      "riscv64":["    mv t2, ra","    jal ra, l2_add_leaf","    jal ra, l2_mul_leaf","    mv ra, t2","    ret"],
    }
    types={
      "arm64":("    add w0, w0, w1","    mul w0, w0, w1"),
      "riscv64":("    addw a0, a0, a1","    mulw a0, a0, a1"),
    }
    require(arch in caller,"unsupported native target")
    code=[*head,*caller[arch],".size l2_scalar, .-l2_scalar"]
    for n,op in zip(("add","mul"),types[arch]):
        symbol=f"l2_{n}_leaf"
        code.extend([".p2align 2",f".type {symbol},%function",symbol+":",op,"    ret",f".size {symbol}, .-{symbol}"])
    return "\n".join([*code,'.section .note.GNU-stack,"",%progbits',""]).encode("ascii")

if __name__=="__main__":
    arch,caller,add,mul,dest=sys.argv[1:]
    origin=accepts(*[Path(p).read_bytes() for p in (caller,add,mul)])
    with Path(dest).open("xb") as f:f.write(output(arch,origin))
