#!/usr/bin/env python3
"""Experimental C2: one typed equality diamond and one definitely assigned join value."""
import re
import sys
from pathlib import Path

def require(ok, why):
    if not ok:
        raise ValueError(why)

def parse(raw):
    require(0 < len(raw)<=8192 and raw.endswith(b"\n") and re.fullmatch(rb"[\x0a\x20-\x7e]+",raw),"invalid typed witness")
    t=raw.decode("ascii").splitlines()
    require(9<=len(t)<=19 and t[0]=="C2 symbol: joinfixture::join","unsupported fixture or size")
    signature=re.fullmatch(r"parameters=\[Int\(U32\), Int\(U32\)\] result=Int\(U32\) variables=\[(.*)\] entry=Start",t[1])
    require(signature,"invalid type profile")
    types=["Int(U32)","Int(U32)"]+signature[1].split(", ")
    require(len(types)<=48,"too many MIR slots")
    def check(n,kind):
        require(0<=n<len(types) and types[n]==kind,"typed local mismatch")
        return n
    def atom(s, init):
        c=re.fullmatch(r"Copy\((\d{1,2})\)",s)
        if c:
            n=check(int(c[1]),"Int(U32)")
            require(n in init,"read from uninitialized or one-arm local")
            return ("l",n)
        c=re.fullmatch(r"Constant\(Int\(U32\), (\d{1,10})\)",s)
        require(c and int(c[1])<=0xffffffff,"not a supported u32 operand")
        return ("c",int(c[1]))
    term=r"(Copy\(\d{1,2}\)|Constant\(Int\(U32\), \d{1,10}\))"
    def assignment(stripped, initialized):
        a=re.fullmatch(r"Assign\((\d{1,2}), Binary\((BitAnd|BitXor), Int\(U32\), "+term+r", "+term+r"\)\)",stripped)
        if a:
            n=check(int(a[1]),"Int(U32)")
            require(n>=2,"parameter mutation outside C2")
            operands=[atom(a[3],initialized),atom(a[4],initialized)]
            initialized.add(n)
            return (n,a[2],operands)
        a=re.fullmatch(r"Assign\((\d{1,2}), Operand\("+term+r"\)\)",stripped)
        require(a,"unapproved instruction in C2")
        n=check(int(a[1]),"Int(U32)");require(n>=2,"parameter mutation outside C2")
        v=atom(a[2],initialized);initialized.add(n)
        return (n,"Copy",[v])
    eq=re.fullmatch(r"0:Assign\((\d{1,2}), Binary\(Eq, Int\(U32\), Copy\(([01])\), Copy\(([01])\)\)\)",t[2])
    require(eq and eq[2]!=eq[3],"need equality comparison of the two parameters")
    cond=check(int(eq[1]),"Bool")
    require(cond>=2 and t[3:5]==[f"0:Cond(Copy({cond}))","0:Then"],"condition not from typed comparison")
    def segment(token,start):
        seen={0,1};writes=[];i=start
        while i<len(t) and t[i]!=token:
            require(t[i].startswith("1:") and len(writes)<3,"unexpected nested control flow or branch length")
            writes.append(assignment(t[i][2:],seen));i+=1
        require(i<len(t) and 0<len(writes)<=3,"missing branch or assignments")
        return i+1,writes,seen
    i,left,left_init=segment("0:Else",5);i,right,right_init=segment("0:EndCond",i)
    merge=left[-1][0]
    require(right[-1][0]==merge and merge in left_init&right_init,"no common branch result definitely assigned")
    # Nothing from one arm can be used after the join through its private locals.
    after={0,1,merge}
    require(i+2==len(t) and t[i].startswith("0:"),"C2 expects one operation after the join and a return")
    final=assignment(t[i][2:],after)
    require(final[1]=="BitXor" and ("l",merge) in final[2],"post-join operation must consume actual branch result")
    require(t[i+1]==f"0:Return(Copy({final[0]}))","return does not consume the post-join result")
    return types,cond,int(eq[2]),int(eq[3]),left,right,final

def leb(n,signed=False):
    out=[]
    while True:
        low=n&127;n>>=7
        done=((n==0 and not low&64) or (n==-1 and bool(low&64))) if signed else n==0
        out.append(low if done else low|128)
        if done:return out
        require(signed or n>=0,"negative length")
def vec(x):return leb(len(x))+x
def sec(i,x):return [i]+vec(x)
def signed(x):return x if x<1<<31 else x-(1<<32)
def lower(parsed,tgt):
    types,cond,first,second,yes,no,final=parsed
    def data(v):
        k,n=v
        return [0x20,*leb(n)] if k=="l" else [0x41,*leb(signed(n),True)]
    if tgt=="wasm":
        def wasm_assign(step):
            dest,op,args=step
            code=[b for a in args for b in data(a)]
            if op!="Copy":code.append({"BitAnd":0x71,"BitXor":0x73}[op])
            return code+[0x21,*leb(dest)]
        code=[1,*leb(len(types)-2),0x7f,0x20,first,0x20,second,0x46,0x21,*leb(cond),0x20,*leb(cond),0x04,0x40]
        for item in yes:code+=wasm_assign(item)
        code.append(0x05)
        for item in no:code+=wasm_assign(item)
        code.extend([0x0b,*wasm_assign(final),0x20,*leb(final[0]),0x0b])
        return bytes([0,97,115,109,1,0,0,0,*sec(1,[1,0x60,2,0x7f,0x7f,1,0x7f]),*sec(3,[1,0]),*sec(7,[1,4,*b"join",0,0]),*sec(10,[1,*vec(code)])])
    require(tgt in ("arm64","riscv64"),"unsupported target")
    arm=tgt=="arm64"
    acts=[*yes,*no,final]
    used={cond,*[d for d,_,_ in acts],*[n for _,_,v in acts for k,n in v if k=="l" and n>=2]}
    require(len(used)<=5,"C2 bounded scratch registers exhausted")
    reg=dict(zip(sorted(used),["w9","w10","w11","w12","w13"] if arm else ["t0","t1","t2","t3","t4"]))
    reg.update({0:"w0" if arm else "a0",1:"w1" if arm else "a1"})
    out=[".text",".p2align 2",".global c2_join",".type c2_join,%function","c2_join:"]
    def emit(s):out.append("    "+s)
    def native_operand(obj,scratch):
        k,n=obj
        if k=="l":return reg[n]
        if arm:
            emit(f"movz {scratch}, #{n&65535}");emit(f"movk {scratch}, #{n>>16}, lsl #16")
        else: emit(f"li {scratch}, {signed(n)}")
        return scratch
    def assign(s):
        dest,op,operands=s
        values=[native_operand(v,r) for v,r in zip(operands,["w15","w16"] if arm else ["t5","t6"])]
        if op=="Copy":emit(f"mv {reg[dest]}, {values[0]}" if not arm else f"mov {reg[dest]}, {values[0]}")
        else:
            name="and" if op=="BitAnd" else "eor" if arm else "xor"
            emit(f"{name} {reg[dest]}, {values[0]}, {values[1]}")
    if arm:
        emit(f"cmp {reg[first]}, {reg[second]}");emit(f"cset {reg[cond]}, eq");emit(f"cbz {reg[cond]}, .Lc2_else")
    else:
        emit(f"xor {reg[cond]}, {reg[first]}, {reg[second]}");emit(f"seqz {reg[cond]}, {reg[cond]}");emit(f"beqz {reg[cond]}, .Lc2_else")
    for item in yes:assign(item)
    emit("b .Lc2_join" if arm else "j .Lc2_join")
    out.append(".Lc2_else:")
    for item in no:assign(item)
    out.append(".Lc2_join:")
    assign(final)
    emit(f"mov w0, {reg[final[0]]}" if arm else f"sext.w a0, {reg[final[0]]}")
    emit("ret")
    return "\n".join([*out,".size c2_join, .-c2_join",'.section .note.GNU-stack,"",%progbits',""]).encode("ascii")

if __name__=="__main__":
    target,source,dest,*arg=sys.argv[1:]
    types,cond,l,r,a,b,final=parse(Path(source).read_bytes())
    require(arg in ([],["swap-predecessors"]),"unknown mutant")
    if arg:a,b=b,a
    with Path(dest).open("xb") as out:out.write(lower((types,cond,l,r,a,b,final),target))
