"""Experimental straight-line memory32 backend for pinned typed Rattle MIR.

This consumes formal locals and immutable MIR metadata, not fixture source.
C/Clang furnish wasm32 storage geometry and byte loads/stores. Only proven
lexical scalar allocations with zero-displacement raw aliases are admitted.
"""
from dataclasses import dataclass
from collections import Counter
import re
from pathlib import Path
import sys


class Unsupported(ValueError):
    pass


def need(test, why):
    if not test:
        raise Unsupported(why)


CT = {"Int(U8)":"u8", "Int(U32)":"u32", "Unit":"u32", "Usize":"up", "NonNull":"up", "RawPointer":"up"}
PTR = {"NonNull", "RawPointer"}
CTYPE = {"Int(U8)"}
RUN = {18098866507862808553:("start_real_stdout","Unit","Unit"),
       7110896757933255108:("leave_real_stdout","Int(U8)","Int(U8)")}


def split(s):
    parts=[]; start=depth=0
    for p,ch in enumerate(s):
        if ch in "([{": depth+=1
        elif ch in ")]}": depth-=1
        need(depth>=0,"unbalanced dump group")
        if ch=="," and depth==0:
            parts.append(s[start:p].strip());start=p+1
    need(depth==0,"unclosed dump group")
    if s[start:].strip():parts.append(s[start:].strip())
    return parts


@dataclass(frozen=True)
class Value:
    ty: str
    code: str
    root: int | None = None


class Lower:
    def __init__(self, blob):
        h, t, *body = blob.splitlines()
        m=re.fullmatch(r"entry=[A-Za-z0-9_:]+\titem=\d+\tparameters=\[\]\tresult=(.+)\tvariables=\[(.*)\]\tforeign=0",h)
        g=re.fullmatch(r"type_terms=\[(.*)\]\ttype_parameter_count=0\tentry=(\w+)",t)
        need(m and g,"not a closed zero-parameter MIR entry")
        self.entry=g[2]
        self.terms=split(g[1]); self.types=[self.ty(z) for z in split(m[2])]
        self.result=self.ty(m[1])
        need(self.result=="Int(U8)", "only u8 status entry admitted")
        need(body and re.fullmatch(r'total_statements=\d+',body[-1]),"missing complete reader receipt")
        self.lines=body[:-1]; self.statement_count=int(body[-1].split('=')[1])
        self.locals={}
        self.active={}
        self.initialized=set()
        self.frames=[]
        self.key=0
        self.stopped=False
        self.code=[]
        self.counts=Counter()
        self.std=[]
        self.direct=None

    def ty(self, x):
        if m:=re.fullmatch(r"Term\((\d+)\)",x):
            i=int(m[1]); need(0<=i<len(self.terms),"unknown type term")
            p=re.fullmatch(r"Type\((.*)\)",self.terms[i])
            need(p and p[1] in CT,"only explicit scalar type terms admitted")
            return p[1]
        need(x in CT,f"unsupported scalar type: {x}")
        return x

    def op(self, s):
        if m:=re.fullmatch(r'Copy\((\d+)\)',s):
            i=int(m[1]); need(i in self.locals, "undefined/dead local")
            v=self.locals[i]
            if v.root is not None:
                need(v.root in self.active,"storage lifetime ended")
            return v
        m=re.fullmatch(r'Constant\((.+), (\d+)\)',s)
        need(m,"unsupported operand")
        t,n=self.ty(m[1]),int(m[2])
        need((t=="Int(U8)" and n<=255) or (t=="Unit" and n==0) or
             (t in {"Usize","Int(U32)"} and n<=4294967295), "unsupported/truncating/absolute constant")
        return Value(t,f"{n}u")

    def local(self, i, v):
        i=int(i)
        need(i<len(self.types),"MIR local out of range")
        t=self.types[i]
        need(v.ty==t or (v.ty in PTR and t in PTR),"type mismatch on assignment")
        self.locals[i]=Value(t,f'v{i}',v.root)
        self.code.append(f"v{i} = ({CT[t]})({v.code});")

    def place(self, s):
        m=re.fullmatch(r'Place \{ pointer: (.+), ty: (.+), projections: (\[.*\]) \}',s)
        need(m and m[3]=="[]","unsupported projection or place")
        p,t=self.op(m[1]),self.ty(m[2])
        need(t in CTYPE and p.ty in PTR and p.root in self.active and self.active[p.root]==t,
             "not the original live scalar storage extent")
        return p,t

    def rval(self, s):
        if m:=re.fullmatch(r'Operand\((.*)\)',s):
            return self.op(m[1])
        if m:=re.fullmatch(r'(AddressOf|Load)\((Place .+)\)',s):
            p,t=self.place(m[2]);self.counts[m[1]]+=1
            if m[1]=="AddressOf":
                return p
            need(p.root in self.initialized,"load before initialization")
            return Value(t,f'*(volatile {CT[t]} *){p.code}')
        if m:=re.fullmatch(r'Intrinsic\((Addr|WithAddr), \[(.*)\]\)',s):
            args=[self.op(x) for x in split(m[2])]
            need(len(args)==(1 if m[1]=='Addr' else 2),"pointer/address arity")
            p=args[0];need(p.ty in PTR and p.root in self.active,"expected address of a live pointer")
            self.counts[m[1]]+=1
            if m[1]=="Addr":
                # Expose the numeric address but retain its observed origin in compilation metadata.
                return Value('Usize',p.code,p.root)
            a=args[1]
            need(a.ty=="Usize" and a.root==p.root,"with_addr requires the exact same rooted address")
            return Value('RawPointer',a.code,p.root)
        raise Unsupported("unsupported rvalue: "+s)

    def body(self):
        indent=0
        consumed=0
        for raw in self.lines:
            if m:=re.fullmatch(r'DIRECT:(\d+)',raw):
                need(self.direct is None,"duplicate direct identity marker")
                self.direct=int(m[1]); continue
            m=re.fullmatch(r'(\d+):(.*)',raw); need(m,"malformed MIR statement")
            depth,s=int(m[1]),m[2]
            need(not self.stopped,"unreachable/large control shape is not accepted")
            if s in ('EndStorage','EndBlock'):
                need(indent>0 and depth==indent-1 and self.direct is None,"invalid scope end")
                f,k=self.frames.pop()
                need((s=="EndStorage")== (f=="slot"),"crossed lexical scopes")
                if f=="slot":
                    del self.active[k];self.initialized.discard(k)
                self.code.append('}');indent-=1;continue
            need(depth==indent,"non-lexical statement order")
            consumed+=1
            if self.direct is not None:
                need(s.startswith('Call('),"unpaired direct-function marker")
            if m:=re.fullmatch(r'WithStorage\((\d+),(.+)\)',s):
                i,t=int(m[1]),self.ty(m[2])
                need(t in CTYPE and i<len(self.types) and self.types[i] in PTR,"non-scalar storage")
                root=self.key;self.key+=1
                self.code.extend(["{",f"volatile {CT[t]} slot{root};"])
                self.frames.append(("slot",root));indent+=1
                self.active[root]=t
                self.local(i,Value(self.types[i],f'(up)&slot{root}',root))
                self.counts['WithStorage']+=1
            elif s=="Block":
                self.code.append("{");self.frames.append(("block",None));indent+=1
            elif m:=re.fullmatch(r'Assign\((\d+), (.+)\)',s):
                self.local(m[1],self.rval(m[2]))
            elif m:=re.fullmatch(r'Store\((Place \{.*\}), (.+)\)',s):
                p,t=self.place(m[1]);v=self.op(m[2])
                need(v.ty==t and v.root is None,"nonmatching or escaping store")
                self.code.append(f'*(volatile {CT[t]} *){p.code} = {v.code};')
                self.initialized.add(p.root);self.counts['Store']+=1
            elif m:=re.fullmatch(r'Call\((\d+), Function\(ItemId \{ hash: (\d+) \}, \[\]\), \[(.*)\]\)',s):
                cid=int(m[2]);need(cid==self.direct and cid in RUN,"unsupported direct runtime call")
                self.direct=None
                name,argty,rty=RUN[cid]
                v=self.op(m[3])
                need(v.ty==argty and v.root is None,"unexpected runtime ABI argument")
                if rty=="Unit":
                    self.code.append(f"{name}();");self.local(m[1],Value("Unit","0u"))
                else:
                    self.local(m[1],Value(rty,f'{name}({v.code})'))
                self.std.append(cid)
            elif m:=re.fullmatch(r'Return\((.*)\)',s):
                v=self.op(m[1]);need(v.ty==self.result and v.root is None and not self.frames,"requires nonescaping root return")
                self.code.append(f"return {v.code};");self.stopped=True
            else:
                raise Unsupported("unsupported control/statement: "+s)
        need(consumed==self.statement_count and not self.frames and self.stopped and self.direct is None, "partial MIR path")
        need(self.std in ([],list(RUN)),"wrong original runtime callback sequence")
        sig="typedef __UINT8_TYPE__ u8;\ntypedef __UINT32_TYPE__ u32;\ntypedef __UINTPTR_TYPE__ up;\n"
        sig+='_Static_assert(sizeof(up)==4 && sizeof(u8)==1, "wasm32 scalar ABI");\n'
        if self.std:
            sig+='void start_real_stdout(void);\nu32 leave_real_stdout(u32);\n'
        decl=[]
        for i,t in enumerate(self.types):
            if any(f"v{i} =" in line for line in self.code):
                decl.append(f"{CT[t]} v{i} __attribute__((unused));")
        return sig+"u8 rattle_lowered_main(void){\n"+"\n".join(decl+self.code)+"\n}\n"


if __name__=='__main__':
    i,o=map(Path,sys.argv[1:])
    lower=Lower(i.read_text())
    o.write_text(lower.body())
    print(dict(lower.counts),lower.std)
