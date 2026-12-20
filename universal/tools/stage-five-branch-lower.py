#!/usr/bin/env python3
"""Lower only the measured two-constant C1 equality shape, from the typed MIR witness."""
from pathlib import Path
import re
import sys

def require(ok, why):
    if not ok:raise ValueError(why)

def read_branch(raw):
    require(len(raw)<=8192 and raw.endswith(b"\n") and re.fullmatch(rb"[\x0a\x20-\x7e]+",raw),"invalid typed witness")
    t=raw.decode("ascii").splitlines()
    require(len(t)==10 and t[0]=="C1 symbol: branchfixture::choose","not the admitted single-Cond fixture")
    variables=re.fullmatch(r"parameters=\[Int\(U32\), Int\(U32\)\] result=Int\(U32\) variables=\[(.*)\] entry=Start",t[1])
    require(variables,"invalid parameters/result/entry")
    types=variables[1].split(", ")
    require(1<=len(types)<=64,"too many typed variable slots")
    def local(v,typ):
        n=int(v)
        require(2<=n<2+len(types) and types[n-2]==typ,"bad local variable type/index")
        return n
    eq=re.fullmatch(r"0:Assign\((\d+), Binary\(Eq, Int\(U32\), Copy\(([01])\), Copy\(([01])\)\)\)",t[2])
    require(eq and eq[2]!=eq[3],"only equality of both original u32 operands")
    cond=local(eq[1],"Bool")
    require(t[3:5]==[f"0:Cond(Copy({cond}))","0:Then"],"branch does not use typed equality")
    yes=re.fullmatch(r"1:Return\(Constant\(Int\(U32\), (\d{1,10})\)\)",t[5])
    require(yes and t[6:8]==["0:Else","0:EndCond"],"not a single terminating arm and empty else")
    fall=re.fullmatch(r"0:Assign\((\d+), Operand\(Constant\(Int\(U32\), (\d{1,10})\)\)\)",t[8])
    require(fall,"fallthrough must be one typed constant copy")
    dst=local(fall[1],"Int(U32)")
    require(t[9]==f"0:Return(Copy({dst}))","fallthrough must return that slot")
    a,b=int(yes[1]),int(fall[2])
    require(0<=a<=0xffffffff and 0<=b<=0xffffffff and a!=b,"invalid or overlapping branch result")
    return int(eq[2]),int(eq[3]),a,b

def leb(n,signed=False):
    out=[]
    while True:
        low=n&127;n>>=7
        done=((n==0 and not low&64) or (n==-1 and bool(low&64))) if signed else n==0
        out.append(low if done else low|128)
        if done:return out
        require(signed or n>=0,"negative block length")
def vec(x):return leb(len(x))+x
def sec(i,x):return [i]+vec(x)
def signed(x):return x if x<1<<31 else x-(1<<32)
def output(target, parsed):
    l,r,a,b=parsed
    if target=="wasm":
        code=[0,0x20,l,0x20,r,0x46,0x04,0x7f,0x41,*leb(signed(a),True),0x05,
              0x41,*leb(signed(b),True),0x0b,0x0b]
        return bytes([0,97,115,109,1,0,0,0,*sec(1,[1,0x60,2,0x7f,0x7f,1,0x7f]),*sec(3,[1,0]),
           *sec(7,[1,6,*b"choose",0,0]),*sec(10,[1,*vec(code)])])
    pre=[".text",".p2align 2",".global c1_choose",".type c1_choose,%function","c1_choose:"]
    if target=="arm64":
        def result(n):
            return [f"    movz w0, #{n&65535}",f"    movk w0, #{n>>16}, lsl #16","    ret"]
        code=[f"    cmp w{l}, w{r}","    b.ne .Lunequal",*result(a),".Lunequal:",*result(b)]
    elif target=="riscv64":
        code=[f"    bne a{l}, a{r}, .Lunequal",f"    li a0, {signed(a)}","    ret",
              ".Lunequal:",f"    li a0, {signed(b)}","    ret"]
    else:raise ValueError("unsupported compilation target")
    return "\n".join([*pre,*code,".size c1_choose, .-c1_choose",'.section .note.GNU-stack,"",%progbits',""]).encode("ascii")

if __name__=="__main__":
    target,source,dest,*control=sys.argv[1:]
    parsed=read_branch(Path(source).read_bytes())
    require(control in ([],["swap-arms"]),"unexpected control")
    if control:parsed=(*parsed[:2],parsed[3],parsed[2])
    with Path(dest).open("xb") as out:out.write(output(target,parsed))
