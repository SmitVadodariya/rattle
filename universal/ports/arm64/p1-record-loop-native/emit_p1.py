#!/usr/bin/env python3
"""Strict local two-u32 record / counted switch slice for native AArch64."""
from dataclasses import dataclass
import json
from pathlib import Path
import re
import sys

class Refused(ValueError): pass
def need(ok, reason):
    if not ok: raise Refused(reason)

# Typed policy, not a hash allowlist: the only accepted effects and lexical
# root/alias are fixed, but type identity and admitted finite induction, cases,
# literal and final-field parameters are read from the actual typed bytes.
SCHEMA = r"""entry=composefixture::candidate::composed	item=@FUNC@	parameters=[Int(U32), Int(U32)]	result=Int(U32)	variables=[NonNull, Int(U32), NonNull, NonNull, Int(U32), Int(U32), Int(U32), Int(U32), Term(0), Bool, Int(U32), Int(U32), Int(U32), Int(U32), Term(0), NonNull, NonNull, Usize, Int(U32), Unit, RawPointer, NonNull, NonNull]	foreign=0
type_terms=[Named(ItemId { hash: @TYPE@ }, [])]	type_parameter_count=0	entry=Start
0:Assign(2, StaticPointer(ItemId { hash: @STATIC@ }))
0:WithStorage(4,Term(0))
1:Assign(10, Construct(Term(0), 0, [Copy(0), Copy(1)]))
1:Store(Place { pointer: Copy(4), ty: Term(0), projections: [] }, Copy(10))
1:Assign(5, AddressOf(Place { pointer: Copy(4), ty: Term(0), projections: [] }))
1:Assign(6, Operand(Constant(Int(U32), @START@)))
1:Assign(7, Load(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, 0)] }))
1:Block
2:Loop
3:Assign(11, Binary(Lt, Int(U32), Copy(6), Constant(Int(U32), @BOUND@)))
3:Cond(Copy(11))
3:Then
4:Assign(12, Operand(Copy(6)))
4:Switch(Copy(12))
4:Arm([@KEY_A@])
5:Assign(13, Operand(Copy(7)))
5:Assign(14, Load(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, 1)] }))
5:Assign(7, Binary(BitXor, Int(U32), Copy(13), Copy(14)))
4:Arm([@KEY_B@])
5:Assign(7, Binary(BitAnd, Int(U32), Copy(7), Constant(Int(U32), @MASK@)))
4:Default
5:Assign(7, Binary(BitXor, Int(U32), Copy(7), Copy(6)))
4:EndSwitch
4:Assign(6, Binary(Add(Strict), Int(U32), Copy(6), Constant(Int(U32), @STEP@)))
3:Else
4:Exit(1)
3:EndCond
2:EndLoop
1:EndBlock
1:Assign(15, Operand(Copy(7)))
1:Store(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, @POST@)] }, Copy(15))
1:Assign(16, Load(Place { pointer: Copy(4), ty: Term(0), projections: [] }))
1:Assign(8, Extract(Copy(16), 0, 0))
1:Assign(9, Extract(Copy(16), 0, 1))
1:Assign(3, Binary(BitXor, Int(U32), Copy(8), Copy(9)))
0:EndStorage
0:Return(Copy(3))
total_statements=27
private_record_id=@TYPE@	definition=Type(TypeDefinition { generics: Generics { parameter_count: 0, terms: [] }, variants: [[Int(U32), Int(U32)]], repr: Repr { orders: [], discriminants: [], tag: None, align: 1, valid: None }, hides_niche: false })
"""
pieces=re.split(r"@([A-Z_]+)@",SCHEMA)
seen=set()
regex=[]
for i,x in enumerate(pieces):
    if i%2==0: regex.append(re.escape(x))
    elif x in seen: regex.append(r"(?P="+x+")")
    else: seen.add(x); regex.append(r"(?P<"+x+r">0|[1-9][0-9]{0,19})")
SHAPE=re.compile("".join(regex))

@dataclass(frozen=True)
class Plan:
    start: int
    limit: int
    step: int
    key_a: int
    key_b: int
    mask: int
    post_field: int

def admit(raw,geometry):
    need(0<len(raw)<=8192 and raw.endswith(b"\n") and re.fullmatch(rb"[\x09\x0a\x20-\x7e]+",raw),"bad typed witness encoding")
    need(geometry=={"u32":[4,4],"pointer":[8,8],"pair":[8,4,0,4]},"unexpected native Pair geometry")
    text=raw.decode("ascii")
    match=SHAPE.fullmatch(text)
    need(match is not None,"outside nonescaping fixed record and counted-switch schema")
    p={k:int(v) for k,v in match.groupdict().items()}
    need(all(0<p[n]<2**64 for n in ("FUNC","TYPE","STATIC")),"invalid pinned identity field")
    # With fixed monotonically increasing counters bounded below 64, the one
    # strict u32 + step cannot overflow and the sole loop necessarily finishes.
    need(0<=p["START"]<p["BOUND"]<=64 and 1<=p["STEP"]<=8,"outside finite strict induction bound")
    counters=range(p["START"],p["BOUND"],p["STEP"])
    need(p["KEY_A"]!=p["KEY_B"] and p["KEY_A"] in counters and p["KEY_B"] in counters,"duplicate or unreachable switch case")
    need(p["POST"] in (0,1) and p["MASK"]<2**32,"invalid field or mask width")
    # StaticPointer(2) is structurally dead: the admitted body has no Copy or
    # Move from that slot, so no address or relocation needs to be materialized.
    need(not re.search(r"\b(?:Copy|Move)\(2\)",text),"live static not admitted")
    return Plan(p["START"],p["BOUND"],p["STEP"],p["KEY_A"],p["KEY_B"],p["MASK"],p["POST"])

def emit(p):
    return "\n".join([
        ".text",".p2align 2",".globl rattle_composed",".type rattle_composed, %function","rattle_composed:",
        "    sub sp, sp, #16","    str w0, [sp, #0]","    str w1, [sp, #4]",
        f"    mov w6, #{p.start}","    ldr w7, [sp, #0]",".Lloop:",
        f"    cmp w6, #{p.limit}","    b.hs .Ldone",
        f"    cmp w6, #{p.key_a}","    b.eq .Lcase_a",
        f"    cmp w6, #{p.key_b}","    b.eq .Lcase_b",
        "    eor w7, w7, w6","    b .Lstep",
        ".Lcase_a:","    ldr w8, [sp, #4]","    eor w7, w7, w8","    b .Lstep",
        ".Lcase_b:",f"    movz w9, #{p.mask&65535}",f"    movk w9, #{p.mask>>16}, lsl #16",
        "    and w7, w7, w9",
        ".Lstep:",f"    add w6, w6, #{p.step}","    b .Lloop",
        ".Ldone:",f"    str w7, [sp, #{4*p.post_field}]",
        "    ldr w8, [sp, #0]","    ldr w9, [sp, #4]","    eor w0, w8, w9","    add sp, sp, #16","    ret",
        ".size rattle_composed, .-rattle_composed",'.section .note.GNU-stack,"",%progbits',"",
    ])

if __name__=="__main__":
    if len(sys.argv)!=4: raise SystemExit("emit_p1.py TYPED-MIR ABI-JSON OUTPUT.S")
    witness,geometry,out=map(Path,sys.argv[1:])
    try: asm=emit(admit(witness.read_bytes(),json.loads(geometry.read_bytes())))
    except (Refused,ValueError) as e:
        print(f"not emitted: {e}",file=sys.stderr)
        raise SystemExit(2)
    with out.open("x",encoding="ascii") as f: f.write(asm)
