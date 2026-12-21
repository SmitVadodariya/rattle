#!/usr/bin/env python3
"""AArch64 lowering for a closed scalar/structured-flow subset of checked Rattle MIR.

Input is canonical AnTT display for the archived MIR artifact, not Rattle source.
Only compiler-typed bool / u8 frame objects are materialized. Local storage cannot
escape, all direct calls are to admitted local functions, and loops are excluded.
"""
from dataclasses import dataclass
import re
import sys
from pathlib import Path

class Refused(ValueError):
    """The bounded backend cannot prove it can lower this term."""

def need(ok, explanation):
    if not ok:
        raise Refused(explanation)

OPERANDS = {
    "M.type_term": 1, "M.int": 1, "M.seq": 2, "M.block": 1,
    "M.with_storage": 3, "M.store": 2, "M.deref": 2, "M.copy": 1,
    "M.operand": 1, "M.assign": 2, "M.load": 1, "M.cond": 3,
    "M.exit": 1, "M.return": 1, "M.constant": 2, "M.call": 3,
    "M.function": 2, "M.bool": 0, "M.u8": 0, "M.non_null": 0,
    "M.usize": 0, "M.u32": 0, "M.unit": 0, "M.raw_pointer": 0,
}
WORD = re.compile(r"[A-Za-z_][A-Za-z_0-9.]*|[0-9]+|[][(){};=∷]")

class Reader:
    def __init__(self, text):
        need(len(text) < 16000, "input exceeds bounded fixture size")
        matches = list(WORD.finditer(text))
        prev = 0
        for m in matches:
            need(not text[prev:m.start()].strip(), "unknown input character")
            prev = m.end()
        need(not text[prev:].strip(), "unknown trailing input")
        self.tokens = [m[0] for m in matches] + ["<EOF>"]
        self.pos = 0

    def pop(self, expected=None):
        t = self.tokens[self.pos]
        need(t != "<EOF>", "unexpected end of term")
        need(expected is None or t == expected, f"expected {expected}; got {t}")
        self.pos += 1
        return t

    def field(self, name):
        self.pop(name)
        self.pop("=")

    def term(self):
        t = self.pop()
        if t == "(":
            arg = self.term()
            self.pop(")")
            return arg
        if t == "[":
            self.pop("]")
            return []
        if t.isdigit():
            need(len(t) <= 7, "integer token exceeds this admitted subset")
            return int(t)
        if t == "M.skip":
            return (t,)
        need(t in OPERANDS, f"unsupported term: {t}")
        args = []
        for i in range(OPERANDS[t]):
            args.append(self.list(self.term,wrapped=True) if t in ("M.call", "M.function") and i == OPERANDS[t]-1 else self.term())
        return (t, *args)

    def list(self, get, wrapped=False):
        paren = wrapped and self.tokens[self.pos] == "("
        if paren:
            self.pop("(")
        out = []
        while self.tokens[self.pos] != "[":
            out.append(get())
            self.pop("∷")
        self.pop("[")
        self.pop("]")
        if paren:
            self.pop(")")
        return out

    def declaration(self):
        self.pop("RattleReference.Encoding.BuiltIn.of_code")
        ident = self.pop()
        need(ident.isdigit() and 0 < int(ident) < 1000000, "invalid function identifier")
        self.pop("record")
        self.pop("{")
        self.field("generics")
        self.pop("record")
        self.pop("{")
        self.field("parameter_count")
        self.pop("0")
        self.pop(";")
        self.field("terms")
        generic_terms = self.list(self.term)
        need(all(t in (("M.type_term", BOOL), ("M.type_term", BYTE)) for t in generic_terms), "non-scalar named type argument")
        self.pop("}")
        self.pop(";")
        self.field("parameters")
        params = self.list(self.term)
        self.pop(";")
        self.field("result")
        result = self.term()
        self.pop(";")
        self.field("variables")
        variables = self.list(self.term)
        self.pop(";")
        self.field("body")
        body = self.term()
        self.pop("}")
        need(len(params) <= 3 and all(type_ in SCALARS for type_ in params), "unsupported call ABI")
        need(result == BYTE, "unsupported result ABI")
        allowed = (*SCALARS, ("M.non_null",), ("M.usize",), ("M.int", ("M.u32",)), ("M.unit",), ("M.raw_pointer",))
        need(len(variables) <= 32 and all(t in allowed for t in variables), "unsupported local table")
        return Declaration(int(ident), params, result, variables, body)

    def module(self):
        self.pop("record")
        self.pop("{")
        for field in ("failures", "skipped"):
            self.field(field)
            self.pop("[")
            self.pop("]")
            self.pop(";")
        self.field("definitions")
        decls = self.list(self.declaration)
        self.pop("}")
        need(self.tokens[self.pos] == "<EOF>", "unexpected trailing tokens")
        need(0 < len(decls) <= 8 and len({d.ident for d in decls}) == len(decls), "invalid function table")
        return decls


BOOL = ("M.bool",)
BYTE = ("M.int", ("M.u8",))
PTR = ("M.non_null",)
SCALARS = (BOOL, BYTE)

@dataclass
class Declaration:
    ident: int
    params: list
    result: tuple
    variables: list
    body: tuple

@dataclass
class State:
    ready: set
    written: set

def meet(states):
    states = [s for s in states if s is not None]
    if not states:
        return None
    return State(set.intersection(*(s.ready for s in states)), set.intersection(*(s.written for s in states)))

def shape(term, kind, arity):
    need(isinstance(term, tuple) and len(term) == arity+1 and term[0] == kind, f"expected {kind}")
    return term[1:]

class Lower:
    def __init__(self, f, functions):
        self.f = f
        self.functions = functions
        self.types = f.params + f.variables
        self.frame = (len(self.types)*16+15) & ~15
        self.lines = []
        self.labels = 0

    def line(self, code):
        self.lines.append("    " + code)

    def label(self):
        self.labels += 1
        return f".L{self.f.ident}_{self.labels}"

    def type(self, local):
        need(type(local) is int and 0 <= local < len(self.types), "local index outside declared table")
        return self.types[local]

    def addr(self, local, storage=False):
        return f"[sp, #{8*(local + len(self.types)*int(storage))}]"

    def local(self, op, reg, v, storage=False):
        self.line(f"{op} w{reg}, {self.addr(v,storage)}")

    def operand(self, op, st, expected, reg):
        if isinstance(op,tuple) and op[0] == "M.constant":
            ty, number = shape(op, "M.constant", 2)
            need(ty == expected and ty in SCALARS and type(number) is int and 0 <= number <= (1 if ty == BOOL else 255), "invalid scalar constant")
            self.line(f"mov w{reg}, #{number}")
        else:
            v, = shape(op, "M.copy", 1)
            need(expected in SCALARS and self.type(v) == expected and v in st.ready, "wrong or uninitialized scalar operand")
            self.local("ldrb", reg, v)

    def pointer(self, expr, active, expected):
        op, declared = shape(expr, "M.deref", 2)
        v, = shape(op, "M.copy", 1)
        need(expected in SCALARS and declared == expected and self.type(v) == PTR and active.get(v) == expected, "pointer is out of lexical lifetime or has wrong referent type")
        return v

    def stmt(self, term, st, active, blocks):
        need(isinstance(term,tuple), "expected structured statement")
        kind, *args = term
        if st is None:
            # Checked MIR may put a no-op continuation after exit or return.
            if kind == "M.skip":
                return None
            if kind == "M.seq":
                a,b = args
                self.stmt(a,None,active,blocks)
                self.stmt(b,None,active,blocks)
                return None
            raise Refused("unreachable nonempty statement")
        if kind == "M.skip":
            return st
        if kind == "M.seq":
            a,b = args
            return self.stmt(b,self.stmt(a,st,active,blocks),active,blocks)
        if kind == "M.block":
            label = self.label()
            exits = []
            flow = self.stmt(args[0],st,active,[(label,exits,set(active))]+blocks)
            self.lines.append(label+":")
            return meet([flow,*exits])
        if kind == "M.exit":
            depth, = args
            need(type(depth) is int and 0 <= depth < len(blocks), "invalid structured exit")
            label,exits,visible = blocks[depth]
            exits.append(State(set(st.ready),st.written & visible))
            self.line(f"b {label}")
            return None
        if kind == "M.cond":
            op,yes,no = args
            otherwise,end = self.label(),self.label()
            self.operand(op,st,BOOL,9)
            self.line(f"cbz w9, {otherwise}")
            a = self.stmt(yes,st,active,blocks)
            if a is not None:
                self.line(f"b {end}")
            self.lines.append(otherwise+":")
            b = self.stmt(no,st,active,blocks)
            self.lines.append(end+":")
            return meet([a,b])
        if kind == "M.with_storage":
            v,ty,body = args
            need(self.type(v)==PTR and v not in active and ty in SCALARS, "unsupported frame storage")
            out = self.stmt(body,State(set(st.ready),st.written-{v}),{**active,v:ty},blocks)
            return None if out is None else State(out.ready,out.written-{v})
        if kind == "M.store":
            dst,op = args
            _,ty = shape(dst,"M.deref",2)
            v = self.pointer(dst,active,ty)
            self.operand(op,st,ty,9)
            self.local("strb",9,v,True)
            return State(st.ready,st.written|{v})
        if kind == "M.assign":
            v,rhs = args
            ty = self.type(v)
            need(ty in SCALARS and isinstance(rhs,tuple), "unsupported assignment")
            if rhs[0] == "M.load":
                vptr = self.pointer(rhs[1],active,ty)
                need(vptr in st.written, "read of uninitialized storage")
                self.local("ldrb",9,vptr,True)
            else:
                op, = shape(rhs,"M.operand",1)
                self.operand(op,st,ty,9)
            self.local("strb",9,v)
            return State(st.ready|{v},st.written)
        if kind == "M.call":
            v,target,ops = args
            ident,generics = shape(target,"M.function",2)
            need(type(ident) is int and ident in self.functions and ident < self.f.ident and not generics, "unadmitted static target or recursion")
            fn = self.functions[ident]
            need(len(ops)==len(fn.params) and self.type(v)==fn.result, "wrong call signature")
            for n,(op,ty) in enumerate(zip(ops,fn.params,strict=True)):
                self.operand(op,st,ty,n)
            self.line(f"bl rattle_{ident}")
            self.local("strb",0,v)
            return State(st.ready|{v},st.written)
        if kind == "M.return":
            op, = args
            self.operand(op,st,self.f.result,0)
            self.line(f"add sp, sp, #{self.frame}")
            self.line("ldp x29, x30, [sp], #16")
            self.line("ret")
            return None
        raise Refused("unsupported statement "+kind)

    def build(self):
        sym = f"rattle_{self.f.ident}"
        self.lines.extend((".p2align 2",f".globl {sym}",f".type {sym}, %function",sym+":"))
        self.line("stp x29, x30, [sp, #-16]!")
        self.line("mov x29, sp")
        self.line(f"sub sp, sp, #{self.frame}")
        for n in range(len(self.f.params)):
            self.local("strb",n,n)
        need(self.stmt(self.f.body,State(set(range(len(self.f.params))),set()),{},[]) is None,"function can fall through without returning")
        self.lines.append(f".size {sym}, .-{sym}")
        return "\n".join(self.lines)

def emit(text):
    try:
        decls = Reader(text).module()
        table = {f.ident:f for f in decls}
        return ".text\n" + "\n".join(Lower(f,table).build() for f in decls) + '\n.section .note.GNU-stack,"",%progbits\n'
    except (RecursionError, TypeError, IndexError) as exc:
        raise Refused("malformed or too-deep fixture") from exc

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("usage: emit.py MIR OUTPUT.S")
    try:
        output = emit(Path(sys.argv[1]).read_text(encoding="utf-8"))
    except Refused as e:
        print(f"not emitted: {e}",file=sys.stderr)
        raise SystemExit(2)
    Path(sys.argv[2]).write_text(output,encoding="utf-8")
