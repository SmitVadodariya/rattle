#!/usr/bin/env python3
"""Lower the small authenticated Rattle scalar stream to one Linux ABI function."""
from pathlib import Path
import re
import sys

def require(ok, reason):
    if not ok:
        raise ValueError(reason)

def verified_ir(raw):
    require(0 < len(raw) <= 8192 and raw[-1:] == b"\n", "Invalid stream length")
    require(re.fullmatch(rb"[\x09\x0a\x20-\x7e]+", raw), "Noncanonical stream bytes")
    lines=raw.decode("ascii").splitlines()
    root=lines[0].split("\t")
    decimal=r"(?:0|[1-9][0-9]{0,9})"
    require(len(root)==3 and root[:2]==["rattle-wasm-i32-v1","2"] and re.fullmatch(decimal,root[2]),"Unexpected Rattle stream profile")
    variables=int(root[2])
    require(variables<=64 and 2<=len(lines)<=65,"Out of profile")
    initial={0,1}
    ops=[]
    def slot(text):
        require(re.fullmatch(decimal,text),"Invalid local number")
        n=int(text)
        require(n<variables+2,"Out of bounds local")
        return n
    def operand(text):
        require(text.startswith(("l","c")),"Invalid operand")
        if text[0]=="l":
            n=slot(text[1:])
            require(n in initial,"Uninitialized local")
            return ("local",n)
        require(re.fullmatch(decimal,text[1:]),"Invalid constant")
        n=int(text[1:])
        require(n<=0xffffffff,"Out of bounds u32")
        return ("constant",n)
    for i,line in enumerate(lines[1:],1):
        op,*args=line.split("\t")
        last=i==len(lines)-1
        if op=="return":
            require(last and len(args)==1,"Misplaced return")
            ops.append((op,None,[operand(args[0])]))
            continue
        require(not last,"No terminating return")
        arity={"copy":2,"add":3,"sub":3,"mul":3,"and":3,"xor":3}
        require(op in arity and len(args)==arity[op],"Unexpected operation or arity")
        dst=slot(args[0]); require(dst>=2,"Parameter write outside this profile")
        ops.append((op,dst,[operand(a) for a in args[1:]]))
        initial.add(dst)
    return variables,ops

def render(target, raw):
    variables,ops=verified_ir(raw)
    frame=((variables+2)*4+15)//16*16
    code=[".text",".p2align 2",".global rattle_scalar",".type rattle_scalar,%function","rattle_scalar:"]
    if target=="arm64":
        emit=lambda s:code.append("    "+s)
        emit(f"sub sp, sp, #{frame}")
        emit("str w0, [sp, #0]");emit("str w1, [sp, #4]")
        regs=("w9","w10")
        def load(arg, reg):
            kind,n=arg
            if kind=="local":emit(f"ldr {reg}, [sp, #{n*4}]")
            else:
                emit(f"movz {reg}, #{n&65535}")
                if n>>16:emit(f"movk {reg}, #{n>>16}, lsl #16")
        for op,dst,args in ops:
            if op=="return":load(args[0],"w0");emit(f"add sp, sp, #{frame}");emit("ret");continue
            load(args[0],regs[0])
            if len(args)==2:
                load(args[1],regs[1])
                name={"add":"add","sub":"sub","mul":"mul","and":"and","xor":"eor"}[op]
                emit(f"{name} w9, w9, w10")
            emit(f"str w9, [sp, #{dst*4}]")
    elif target=="riscv64":
        emit=lambda s:code.append("    "+s)
        emit(f"addi sp, sp, -{frame}")
        emit("sw a0, 0(sp)");emit("sw a1, 4(sp)")
        def load(arg, reg):
            kind,n=arg
            if kind=="local":emit(f"lw {reg}, {n*4}(sp)")
            else:emit(f"li {reg}, {n if n < 1<<31 else n-(1<<32)}")
        for op,dst,args in ops:
            if op=="return":load(args[0],"a0");emit(f"addi sp, sp, {frame}");emit("ret");continue
            load(args[0],"t0")
            if len(args)==2:
                load(args[1],"t1")
                name={"add":"addw","sub":"subw","mul":"mulw","and":"and","xor":"xor"}[op]
                emit(f"{name} t0, t0, t1")
            emit(f"sw t0, {dst*4}(sp)")
    else: raise ValueError("Unknown target")
    return "\n".join([*code,".size rattle_scalar, .-rattle_scalar",'.section .note.GNU-stack,"",%progbits',""])

if __name__=="__main__":
    target,data=sys.argv[1:]
    raw=Path(data).read_bytes()
    sys.stdout.write(render(target,raw))
