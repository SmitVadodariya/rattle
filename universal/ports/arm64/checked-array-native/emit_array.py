#!/usr/bin/env python3
"""Admit and lower the checked local-u32-array projection slice for AArch64 LP64."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

class Refused(ValueError): pass

def need(ok, why):
    if not ok: raise Refused(why)

def guard_number(v, width):
    n=int(v)
    need(0<=n<(1<<width),"value outside its exact unsigned width")
    return n

@dataclass(frozen=True)
class Plan:
    count: int
    constants: list[int]
    sentinel: int
    mask: int
    size: int
    alignment: int
    stride: int

def admit(raw, geometry):
    need(0<len(raw)<=8192 and raw.endswith(b"\n") and re.fullmatch(rb"[\x09\x0a\x20-\x7e]+",raw),"bad typed witness encoding")
    need(geometry=={"usize":[8,8],"pointer":[8,8],"u32":[4,4],"arrays":[[n,4*n,4,4] for n in range(1,33)]},"unexpected actual AArch64 ABI geometry")
    text=raw.decode("ascii")
    cursor=iter(text.splitlines())
    def one(regex, label):
        line=next(cursor,"")
        result=re.fullmatch(regex,line)
        need(result is not None, f"wrong {label}: {line}")
        return result
    hd=one(r"entry=([A-Za-z_][A-Za-z0-9_]*(?:::[A-Za-z_][A-Za-z0-9_]*)+)\titem=(\d+)\tparameters=\[Usize, Int\(U32\)\]\tresult=Int\(U32\)\tvariables=\[([^][]*)\]\tforeign=0","function header")
    guard_number(hd[2],64)
    var=["Usize","Int(U32)"]+hd[3].split(", ")
    permitted={"Int(U32)","NonNull","Bool","Term(2)","Usize","Unit","RawPointer"}
    need(len(var)<=45 and set(var)<=permitted,"outside the supported local types")
    ty=lambda n:var[n] if 0<=n<len(var) else None
    ready={0,1}
    def assign(v, expect):
        need(ty(v)==expect and v not in ready, f"wrong type or duplicate local {v}")
        ready.add(v)
    num=r"(\d+)"
    copies=lambda n:rf"Copy\({n}\)"
    type_match=one(r"type_terms=\[Type\(Int\(U32\)\), Const\((\d+)\), Array\(0, 1\)\]\ttype_parameter_count=0\tentry=Start","concrete array type")
    count=int(type_match[1])
    need(1<=count<=32,"length outside the bounded fixed-slot slice")
    root=int(one(r"0:WithStorage\((\d+),Term\(2\)\)","lexical root")[1])
    assign(root,"NonNull")
    guard=one(r"1:Assign\((\d+), Binary\(Ge, Usize, Copy\(0\), Constant\(Usize, (\d+)\)\)\)","dominant unsigned bound")
    test,bound=map(int,guard.groups())
    need(bound==count,"guard does not match the concrete element count")
    assign(test,"Bool")
    one(rf"1:Cond\({copies(test)}\)","condition on unsigned guard")
    one(r"1:Then","invalid branch")
    sent=guard_number(one(r"2:Return\(Constant\(Int\(U32\), (\d+)\)\)","early sentinel")[1],32)
    one(r"1:Else","empty valid arm")
    one(r"1:EndCond","closed guard")
    constants=[]
    values=[]
    for _ in range(count):
        v,c=one(r"1:Assign\((\d+), Binary\(BitXor, Int\(U32\), Copy\(1\), Constant\(Int\(U32\), (\d+)\)\)\)","one initializer per array cell").groups()
        v=int(v); assign(v,"Int(U32)")
        values.append(copies(v))
        constants.append(guard_number(c,32))
    args=", ".join(values)
    array=int(one(rf"1:Assign\({num}, Construct\(Term\(2\), 0, \[{args}\]\)\)","closed construction in typed order")[1])
    assign(array,"Term(2)")
    one(rf"1:Store\(Place \{{ pointer: {copies(root)}, ty: Term\(2\), projections: \[\] \}}, {copies(array)}\)","whole-array initialization")
    index=int(one(r"1:Assign\((\d+), Operand\(Copy\(0\)\)\)","admitted index value")[1])
    assign(index,"Usize")
    p=int(one(rf"1:Assign\({num}, AddressOf\(Place \{{ pointer: {copies(root)}, ty: Term\(2\), projections: \[Element\({copies(index)}\)\] \}}\)\)","bounded projection within root")[1])
    assign(p,"NonNull")
    read=int(one(rf"1:Assign\({num}, Load\(Place \{{ pointer: {copies(p)}, ty: Int\(U32\), projections: \[\] \}}\)\)","one in-lifetime scalar load")[1])
    assign(read,"Int(U32)")
    ret,mask=one(rf"1:Assign\({num}, Binary\(BitAnd, Int\(U32\), {copies(read)}, Constant\(Int\(U32\), {num}\)\)\)","result mask").groups()
    assign(int(ret),"Int(U32)")
    mask=guard_number(mask,32)
    need(sent&mask!=sent,"sentinel could alias a successful value")
    one(r"0:EndStorage","no pointer escape")
    one(rf"0:Return\({copies(ret)}\)","scalar return")
    one(rf"total_statements={11+count}","end of typed instructions")
    need(next(cursor,None) is None,"trailing typed instructions")
    n,size,alignment,stride=geometry["arrays"][count-1]
    need(count==n and size==(count-1)*stride+alignment,"invalid AArch64 private extent")
    return Plan(count,constants,sent,mask,size,alignment,stride)

def materialize(reg,value):
    return [f"    movz w{reg}, #{value&65535}",f"    movk w{reg}, #{value>>16}, lsl #16"]

def lower(plan):
    frame=(plan.size+15)&~15
    lines=[".text",".p2align 2",".globl rattle_checked_array",".type rattle_checked_array, %function","rattle_checked_array:",
        f"    cmp x0, #{plan.count}","    b.hs .Lout_of_domain",f"    sub sp, sp, #{frame}"]
    for i,c in enumerate(plan.constants):
        lines+=materialize(9,c)+["    eor w9, w9, w1",f"    str w9, [sp, #{i*plan.stride}]"]
    lines+=["    ldr w9, [sp, x0, lsl #2]"]+materialize(10,plan.mask)+[
        "    and w0, w9, w10",f"    add sp, sp, #{frame}","    ret",".Lout_of_domain:"]
    lines+=materialize(0,plan.sentinel)+["    ret",".size rattle_checked_array, .-rattle_checked_array",
        '.section .note.GNU-stack,"",%progbits']
    return "\n".join(lines)+"\n"

if __name__=="__main__":
    if len(sys.argv)!=4: raise SystemExit("emit_array.py TYPED-MIR ABI-JSON OUTPUT.S")
    witness,geometry,out=map(Path,sys.argv[1:])
    try:
        plan=admit(witness.read_bytes(),json.loads(geometry.read_bytes()))
        code=lower(plan)
    except (Refused, ValueError) as e:
        print(f"not emitted: {e}",file=sys.stderr)
        raise SystemExit(2)
    with out.open("x",encoding="ascii") as stream: stream.write(code)
