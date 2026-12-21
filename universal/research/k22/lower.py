"""Closed memory32 aggregate extension of K21's typed textual MIR front end.
Types/projections come from checked source/MIR declarations, not fixture outputs.
Represent pointers only as live lexical region IDs plus checked byte positions.
"""
from pathlib import Path
from collections import Counter
import re
import importlib.util
from typing import NamedTuple
import sys

previous=Path(__file__).resolve().parents[1]/'k21'/'lower.py'
spec=importlib.util.spec_from_file_location('k21_typed_mir',previous)
module=importlib.util.module_from_spec(spec);sys.modules[spec.name]=module
spec.loader.exec_module(module)
split,need,Unsupported,PTR=module.split,module.need,module.Unsupported,module.PTR

N_MAX=16
BYTE="Int(U8)"
SCALAR={BYTE,"Bool","Usize","Int(U32)","Unit"}
# Test/research subset: all aggregate fields are u8, so exact extent and
# 1-byte alignment follow from the verified repr(C) declaration and C probe.
class Ty(NamedTuple):
    kind:str
    width:int=0
    identity:int=0
    @property
    def size(self):
        return self.width if self.kind in ('record','array') else 1 if self.kind==BYTE else 0
    @property
    def agg(self):
        return self.kind in ('record','array')


def schema(source, declaration):
    rec=re.fullmatch(r'definition=(\w+)::(\w+)\titem=(\d+)\ttyped=Type\(TypeDefinition \{ generics: Generics \{ parameter_count: 0, terms: \[\] \}, variants: \[\[(.*)\]\], repr: Repr \{ orders: \[\], discriminants: \[\], tag: None, align: 1, valid: None \}, hides_niche: false \}\)\n?',declaration)
    need(rec,"not a closed, default-placement scalar record MIR declaration")
    m=re.search(r'#\[repr\(C\)\]\n(?:pub )?struct '+rec[2]+r' \{\n((?:    (?:pub )?\w+: u8,\n)+)\}',source)
    need(m,'explicit repr(C) byte-only source witness required')
    names=re.findall(r'^\s+(?:pub )?(\w+): u8,$',m[1],re.M)
    need(1<=len(names)<=N_MAX and len(set(names))==len(names) and split(rec[4])==[BYTE]*len(names),
         'source and MIR field order/type inventory mismatch')
    return Ty('record',len(names),int(rec[3])),names


class Code:
    def __init__(self,dump,record,symbols):
        h,t,*b=dump.splitlines()
        m=re.fullmatch(r'entry=[A-Za-z0-9_:]+\titem=(\d+)\tparameters=\[\]\tresult=(.+)\tvariables=\[(.*)\]\tforeign=0',h)
        g=re.fullmatch(r'type_terms=\[(.*)\]\ttype_parameter_count=0\tentry=Start',t)
        need(m and g,'requires closed nullary MIR from the official reader')
        self.record=record; self.symbols=symbols; self.term=split(g[1]);self.id=int(m[1])
        self.result=self.ty(m[2]);self.var=[self.ty(z) for z in split(m[3])]
        need(self.result in (record,Ty(BYTE)) and 1<=len(self.var)<=96,'unsupported return/frame geometry')
        need(b and re.fullmatch(r'total_statements=\d+',b[-1]),'missing body receipt')
        self.lines=b[:-1]; self.n=int(b[-1].split('=')[1]);self.counts=Counter()
        self.source=[]; self.frames=[]; self.lastid=0;self.memory=[];self.used=set(); self.regions=0

    def ty(self,z):
        if z in SCALAR|PTR:
            return Ty(z)
        if m:=re.fullmatch(r'Term\((\d+)\)',z):
            i=int(m[1]);need(i<len(self.term),'term out of range')
            s=self.term[i]
            if n:=re.fullmatch(r'Type\((.*)\)',s):
                need(n[1] in SCALAR|PTR,'unsupported recursive type');return Ty(n[1])
            if n:=re.fullmatch(r'Named\(ItemId \{ hash: (\d+) \}, \[\]\)',s):
                need(int(n[1])==self.record.identity,'unknown named type');return self.record
            if n:=re.fullmatch(r'Array\((\d+), (\d+)\)',s):
                a,k=[int(v) for v in n.groups()]
                need(max(a,k)<len(self.term) and self.term[a]=='Type(Int(U8))','unsupported array element')
                length=re.fullmatch(r'Const\((\d+)\)',self.term[k])
                need(length and 1<=int(length[1])<=N_MAX,'unsupported array extent')
                return Ty('array',int(length[1]))
        raise Unsupported('unsupported type: '+z)

    def loc(self,i):
        j=int(i);need(j<len(self.var),'unknown frame local');return j,self.var[j]

    def op(self,p):
        if m:=re.fullmatch(r'Copy\((\d+)\)',p):
            j,t=self.loc(m[1]);self.used.add(j)
            return t,f'require(v[{j}])'
        if m:=re.fullmatch(r'Constant\((.*), (\d+)\)',p):
            t,n=self.ty(m[1]),int(m[2]); limits={BYTE:255,'Bool':1,'Usize':0xffffffff,'Int(U32)':0xffffffff,'Unit':0}
            need(t.kind in limits and n<=limits[t.kind],'numeric constant is not a target scalar')
            return t,f'num({n}u)'
        raise Unsupported('operand: '+p)

    def put(self,i,t,e):
        j,goal=self.loc(i);self.used.add(j)
        need(t==goal or (t.kind in PTR and goal.kind in PTR),'wrong MIR assignment type')
        self.source.append(f'v[{j}] = {e};')

    def place(self,p):
        m=re.fullmatch(r'Place \{ pointer: (Copy\(\d+\)), ty: (.+), projections: (\[.*\]) \}',p)
        need(m,'unsupported Place')
        pt,e=self.op(m[1]);t=self.ty(m[2]);need(pt.kind in PTR and t.size>0,'not a typed lexical memory view')
        d=split(m[3][1:-1])
        log=list(d)
        view=2 if t.kind=='record' else 3 if t.kind=='array' else 1
        need(len(d)<=1,'no arbitrary chained projections')
        if not d:
            return t,f"place(regions, {e}, 0u, {t.size}u, {view}u, 0u, {int(pt.kind=='RawPointer')}u)",log
        if j:=re.fullmatch(r'Field\(0, (\d+)\)',d[0]):
            n=int(j[1]);need(t.kind=='record' and n<t.size,'field outside actual record')
            self.counts['Field']+=1;off=f'{n}u'
        elif j:=re.fullmatch(r'Element\((Copy\(\d+\)|Constant\(Usize, \d+\))\)',d[0]):
            idx,index=self.op(j[1]);need(t.kind=='array' and idx==Ty('Usize'),'foreign array projection type')
            self.counts['Element']+=1;off=f'ai({index}.val, {t.size}u)'
        else:
            raise Unsupported('unsupported projection: '+d[0])
        return Ty(BYTE),f'place(regions, {e}, {off}, {t.size}u, {view}u, 1u, 0u)',log

    def rv(self,s):
        if m:=re.fullmatch(r'Operand\((.*)\)',s):return self.op(m[1])
        if m:=re.fullmatch(r'Construct\((Term\(\d+\)), 0, \[(.*)\]\)',s):
            t=self.ty(m[1]);a=[self.op(x) for x in split(m[2])]
            need(t==self.record and len(a)==t.size and all(y==Ty(BYTE) for y,_ in a),'not the exact untagged byte-field constructor')
            self.counts['Construct']+=1
            return t,'(V){ .defined=1u, .bytes={'+', '.join(f'(u8){x}.val' for _,x in a)+'} }'
        if m:=re.fullmatch(r'(AddressOf|Load)\((Place .+)\)',s):
            t,x,d=self.place(m[2]);self.counts[m[1]]+=1
            if m[1]=='AddressOf':
                return Ty('NonNull'),x
            if t.agg:
                return t,f'rd(regions, {x}, {t.size}u, 1u)'
            return t,f'rd(regions, {x}, 1u, 0u)'
        if m:=re.fullmatch(r'Binary\((Add\(Strict\)|Add\(Wrapping\)|Lt|Ne), (Int\(U8\)|Usize), (.+)\)',s):
            o,t=m[1],self.ty(m[2]);v=split(m[3]);need(len(v)==2,'binary arity')
            a,b=[self.op(x) for x in v];need(a[0]==b[0]==t,'binary operand types')
            x,y=a[1]+'.val',b[1]+'.val'
            self.counts[o]+=1
            if o=='Add(Strict)' and t==Ty(BYTE):return t,f'num(strict8({x}, {y}))'
            if o=='Add(Wrapping)' and t==Ty('Usize'):return t,f'num({x} + {y})'
            if o in ('Lt','Ne'):return Ty('Bool'),f'num({x} '+{'Lt':'<','Ne':'!='}[o]+f' {y})'
            raise Unsupported('unsupported arithmetic mode')
        if m:=re.fullmatch(r'Cast\((Usize|Bool), Int\(U8\), (.*)\)',s):
            t,x=self.op(m[2]);need(t==Ty(m[1]),'bad cast')
            self.counts['Cast']+=1;return Ty(BYTE),f'num((u8){x}.val)'
        raise Unsupported('rvalue: '+s)

    def fresh(self):
        i=self.lastid;self.lastid+=1;return i

    def emit(self,name):
        pending=None;count=0;returns=0
        for line in self.lines:
            if m:=re.fullmatch(r'DIRECT:(\d+)',line):
                need(pending is None,'unpaired callee marker');pending=int(m[1]);continue
            m=re.fullmatch(r'(\d+):(.*)',line);need(m,'malformed MIR line')
            depth,s=int(m[1]),m[2]
            if s in ('Then','Else','EndCond','EndBlock','EndLoop','EndStorage'):
                need(self.frames and depth==len(self.frames)-1 and pending is None,'bad scope terminator')
                f,label,state=self.frames[-1]
                if s in ('Then','Else'):
                    need(f=='cond' and state==('init' if s=='Then' else 'then'),'bad branch order')
                    self.frames[-1]=(f,label,'then' if s=='Then' else 'else')
                    if s=='Else':self.source.append('} else {')
                    continue
                need({'EndCond':'cond','EndBlock':'block','EndLoop':'loop','EndStorage':'slot'}[s]==f,'crossing control scopes')
                self.frames.pop()
                if f=='slot':self.source.append(f'regions[{label}].live=0u;')
                elif f=='block':self.source.append(f'end{label}: ;')
                elif f=='loop':self.source.append(f'goto top{label};')
                elif f=='cond':
                    need(state=='else','incomplete branch');self.source.append('}')
                continue
            need(depth==len(self.frames),'nonlexical branch depth')
            count+=1
            if pending is not None:
                need(s.startswith('Call('),'callee marker not adjacent')
            if m:=re.fullmatch(r'WithStorage\((\d+),(.+)\)',s):
                # No regions created inside flow. Every Exit below is required
                # to stay within its allocated lexical regions.
                need(all(f=='slot' for f,_,_ in self.frames),'storage under active control is not proved')
                i,t=m[1],self.ty(m[2]);need(t.size>0,'unsupported storage layout')
                r=self.regions;self.regions+=1;need(r<8,'lexical allocation budget')
                k={'record':2,'array':3,BYTE:1}[t.kind]
                self.frames.append(('slot',r,None))
                self.source.append(f'regions[{r}]=(Region){{.len={t.size}u,.layout={k}u,.live=1u}};')
                self.put(i,Ty('NonNull'),f'ptr({r}u, 0u, {t.size}u, {k}u)')
                self.counts['WithStorage']+=1
            elif s in ('Block','Loop'):
                f=self.fresh()
                self.frames.append((s.lower(),f,None));self.counts[s]+=1
                if s=='Loop':self.source.append(f'top{f}: if (budget--==0u) die();')
            elif m:=re.fullmatch(r'Cond\((.*)\)',s):
                t,x=self.op(m[1]);need(t==Ty('Bool'),'conditional needs bool')
                self.frames.append(('cond',None,'init'));self.source.append(f'if ({x}.val) {{')
                self.counts['Cond']+=1
            elif m:=re.fullmatch(r'Exit\((\d+)\)',s):
                exits=[(j,f,k) for j,(f,k,_) in enumerate(self.frames) if f in ('block','loop')][::-1]
                ix=int(m[1]);need(ix<len(exits),'unbound structured exit')
                j,f,k=exits[ix]
                need(all(z[0]!='slot' for z in self.frames[j+1:]),'Exit crosses storage lifetime')
                self.source.append('goto '+('end' if f=='block' else 'top')+f'{k};')
                self.counts['Exit']+=1
            elif m:=re.fullmatch(r'Assign\((\d+), (.+)\)',s):
                t,x=self.rv(m[2]);self.put(m[1],t,x)
            elif m:=re.fullmatch(r'Store\((Place \{.*\}), (.+)\)',s):
                t,p,_=self.place(m[1]);st,x=self.op(m[2]);need(t==st,'typed store extent')
                self.source.append(f'wr(regions, {p}, {x}, {t.size}u, {int(t.agg)}u);')
                self.counts['Store']+=1
            elif m:=re.fullmatch(r'Call\((\d+), Function\(ItemId \{ hash: (\d+) \}, \[\]\), \[\]\)',s):
                i=int(m[2]);need(i==pending and i in self.symbols and i!=self.id,'unverified direct function binding')
                cname,t=self.symbols[i];self.put(m[1],t,cname+'()');pending=None;self.counts['Call']+=1
            elif m:=re.fullmatch(r'Return\((.*)\)',s):
                t,x=self.op(m[1]);need(t==self.result and (t.agg or t==Ty(BYTE)),'pointer escape or incompatible return')
                need(pending is None,'discarded live call');self.source.append(f'return {x};');returns+=1
            else:
                raise Unsupported('unsupported statement: '+s)
        need(not self.frames and pending is None and returns>0 and count==self.n,'partial MIR, count, or fallthrough')
        targets=set(re.findall(r'goto (end\d+);','\n'.join(self.source)))
        self.source=[s for s in self.source if not re.fullmatch(r'end\d+: ;',s) or s.split(':')[0] in targets]
        return f'static V {name}(void){{\n V v[{len(self.var)}]={{0}}; Region regions[8]={{0}}; unsigned budget __attribute__((unused))=1024u;\n (void)regions;\n'+'\n'.join(self.source)+'\n die();\n}\n'


def translate(root,out,app_override=None,layout_override=None):
    source=(root/'records.rt').read_text()
    rec,names=schema(source,layout_override or (root/'original-layout.txt').read_text())
    header=(Path(__file__).parent/'abi.h').read_text()
    typedef='typedef struct { '+ ' '.join('u8 '+x+';' for x in names)+' } geometry;\n'
    typedef+=f'_Static_assert(sizeof(geometry)=={rec.width}u && _Alignof(geometry)==1u,"byte record extent");\n'
    typedef+='\n'.join(f'_Static_assert(__builtin_offsetof(geometry,{x})=={i}u,"declared C field extent");' for i,x in enumerate(names))+'\n'
    for variant in ('original','mutant'):
        constructor=Code((root/f'{variant}-record.txt').read_text(),rec,{})
        need(constructor.result==rec,'producer type is not the witnessed byte record')
        app=Code(app_override or (root/f'{variant}-main.txt').read_text(),rec,{constructor.id:('original_producer',rec)})
        c=constructor.emit('original_producer')
        a=app.emit('original_app')
        if out is not None:
            (out/f'{variant}.c').write_text(header+'\n'+typedef+c+a+'\nu8 rattle_lowered_main(void){return (u8)original_app().val;}\n')
            (out/f'{variant}-inventory.txt').write_text(str(dict(constructor.counts))+'\n'+str(dict(app.counts))+'\n')


if __name__=='__main__':
    translate(*map(Path,sys.argv[1:]))
