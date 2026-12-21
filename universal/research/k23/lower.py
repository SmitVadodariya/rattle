"""Mixed-width value extension. Reuses K22's typed MIR grammar primitives.
The sole admitted aggregate is an untagged closed integer record with explicit
physical field order in genuine MIR. All fields are initialized or read
individually; padding is never read, serialized, copied or exposed.
"""
from pathlib import Path
from collections import Counter
import importlib.util
import re
import sys

prior=Path(__file__).resolve().parents[1]/'k22'/'lower.py'
spec=importlib.util.spec_from_file_location('k22_aggregate_mir',prior)
prev=importlib.util.module_from_spec(spec);sys.modules[spec.name]=prev
spec.loader.exec_module(prev)
split,need,Unsupported=prev.split,prev.need,prev.Unsupported

NAME={'Int(U8)':'u8','Int(U64)':'u64','Int(U128)':'u128','Int(I128)':'i128','Int(I32)':'i32','Bool':'u8'}
BYTES={'Int(U8)':1,'Int(U64)':8,'Int(U128)':16,'Int(I128)':16,'Int(I32)':4,'Bool':1}
IGNORE={'RawPointer','NonNull','Usize','Int(U32)','Unit'}
HEADER=r"""
typedef __UINT8_TYPE__ u8;
typedef __INT32_TYPE__ i32;
typedef __UINT64_TYPE__ u64;
typedef unsigned __int128 u128;
typedef __int128 i128;
_Static_assert(sizeof(void*)==4,"only wasm32 this round");
_Static_assert(sizeof(u128)==16 && _Alignof(u128)==16,"Wasm Basic C ABI int128");
static __attribute__((unused,noreturn)) void trap(void){__builtin_trap();}
static __attribute__((unused)) void ready(u8 flag){if(!flag)trap();}
"""


class Layout:
    def __init__(self,decl):
        p=r'definition=[A-Za-z0-9_:]+\titem=(\d+)\ttyped=Type\(TypeDefinition \{ generics: Generics \{ parameter_count: 0, terms: \[\] \}, variants: \[\[(.*)\]\], repr: Repr \{ orders: \[\[([0-9, ]+)\]\], discriminants: \[\], tag: None, align: 1, valid: None \}, hides_niche: false \}\)\n?'
        m=re.fullmatch(p,decl);need(m,'unknown or tagged aggregate layout')
        self.id=int(m[1]);self.ts=split(m[2]);self.order=list(map(int,split(m[3])))
        need(2<=len(self.ts)<=8 and all(t in BYTES and t!='Bool' for t in self.ts),'not a supported mixed integer record')
        need(sorted(self.order)==list(range(len(self.ts))),'MIR physical order is not a permutation')
        self.align=max(map(BYTES.get,self.ts));n=0;self.offset={}
        for i in self.order:
            a=BYTES[self.ts[i]];n=(n+a-1)//a*a;self.offset[i]=n;n+=a
        self.size=(n+self.align-1)//self.align*self.align
        need(self.size<=64,'aggregate exceeds local-only budget')

    def c(self):
        members=' '.join(f'{NAME[self.ts[i]]} f{i};' for i in self.order)
        out=f'typedef struct {{ {members} }} R;\n'
        out+=f'_Static_assert(sizeof(R)=={self.size} && _Alignof(R)=={self.align},"private aggregate extent/alignment");\n'
        return out+'\n'.join(f'_Static_assert(__builtin_offsetof(R,f{i})=={self.offset[i]},"MIR physical field offset");' for i in self.order)+'\n'

    def c_probe(self):
        # Compile this separately; do not use tester-supplied constants at runtime.
        out=HEADER+self.c()
        for name,expr in [('size','sizeof(R)'),('alignment','_Alignof(R)')]+[(f'field_{i}',f'__builtin_offsetof(R,f{i})') for i in range(len(self.ts))]:
            out+=f'__attribute__((export_name("{name}"))) unsigned probe_{name}(void){{return {expr};}}\n'
        return out


def constant(t,n):
    need(t in BYTES and 0<=n<1<<(8*BYTES[t]),'constant outside target width')
    if t=='Bool':need(n<=1,'bad Bool bit pattern')
    if BYTES[t]<16:
        return f'(({NAME[t]})0x{n:x}ull)'
    hi=n>>64;lo=n&((1<<64)-1)
    return f'(({NAME[t]})((((u128)0x{hi:x}ull)<<64) | (u128)0x{lo:x}ull))'


class Body:
    def __init__(self,dump,layout):
        h,g,*b=dump.splitlines()
        m=re.fullmatch(r'entry=[A-Za-z0-9_:]+\titem=(\d+)\tparameters=\[(.*)\]\tresult=(.+)\tvariables=\[(.*)\]\tforeign=0',h)
        t=re.fullmatch(r'type_terms=\[(.*)\]\ttype_parameter_count=0\tentry=Start',g)
        need(m and t,'not a closed typed function')
        self.layout=layout;self.terms=split(t[1]);self.id=int(m[1])
        self.args=tuple(self.ty(x) for x in split(m[2])); self.ret=self.ty(m[3])
        self.types=self.args+tuple(self.ty(x) for x in split(m[4]))
        need(all(x in NAME for x in self.args) and self.ret in NAME and len(self.types)<=64,'no exported/aggregate/pointer ABI')
        need(b and re.fullmatch(r'total_statements=\d+',b[-1]),'no complete MIR receipt')
        self.n=int(b[-1].split('=')[1]);self.body=b[:-1];self.uses=set()
        self.code=[];self.frames=[];self.serial=0;self.ops=Counter()

    def ty(self,t):
        if t in NAME or t in IGNORE:return t
        if m:=re.fullmatch(r'Term\((\d+)\)',t):
            i=int(m[1]);need(i<len(self.terms),'unknown term')
            if self.terms[i]==f'Named(ItemId {{ hash: {self.layout.id} }}, [])':return 'R'
        raise Unsupported('unsupported type '+t)

    def index(self,i):
        j=int(i);need(j<len(self.types),'unknown typed local')
        self.uses.add(j)
        return j,self.types[j]

    def op(self,s):
        if m:=re.fullmatch(r'Copy\((\d+)\)',s):
            i,t=self.index(m[1]);need(t in NAME,'raw pointers and aggregate byte copies are not admitted')
            return t,f'(ready(live{i}), v{i})'
        m=re.fullmatch(r'(?:Wide)?Constant\((.*), (\d+)\)',s);need(m,'unknown scalar operand')
        t,n=self.ty(m[1]),int(m[2]);return t,constant(t,n)

    def put(self,dst,t,x):
        i,target=self.index(dst);need(t==target and target in NAME,'incompatible scalar assignment')
        self.code.append(f'v{i}={x}; live{i}=1u;')

    def assign(self,d,s):
        if m:=re.fullmatch(r'Construct\((Term\(\d+\)), 0, \[(.*)\]\)',s):
            i,t=self.index(d);need(t=='R' and self.ty(m[1])==t,'unknown aggregate constructor')
            lhs=[self.op(x) for x in split(m[2])]
            need([x[0] for x in lhs]==self.layout.ts,'construct would leave a field uninitialized or mistyped')
            self.code+= [f'v{i}.f{j}={v};' for j,(_,v) in enumerate(lhs)]
            self.code.append(f'live{i}=1u;');self.ops['Construct']+=1;return
        if m:=re.fullmatch(r'Extract\(Copy\((\d+)\), 0, (\d+)\)',s):
            i,t=self.index(m[1]);j=int(m[2])
            need(t=='R' and j<len(self.layout.ts),'field outside the witnessed aggregate')
            self.put(d,self.layout.ts[j],f'(ready(live{i}), v{i}.f{j})');self.ops['Extract']+=1;return
        if m:=re.fullmatch(r'Operand\((.*)\)',s):
            self.put(d,*self.op(m[1]));return
        if m:=re.fullmatch(r'Cast\((Int\(U64\)), (Int\([UI]128\)), (.*)\)',s):
            t,x=self.op(m[3]);need(t==m[1],'cast source mismatch')
            self.put(d,m[2],f'(({NAME[m[2]]}){x})');self.ops['Widen']+=1;return
        if m:=re.fullmatch(r'Binary\((Add\(Strict\)|Sub\(Strict\)|Shr\(Strict\)|Ge|Le|Gt|Eq), (Int\([A-Z0-9]+\)), (.*)\)',s):
            a=split(m[3]);need(len(a)==2,'binary arity')
            lt,x=self.op(a[0]);rt,y=self.op(a[1]);op,t=m[1],m[2];need(lt==t,'binary type mismatch')
            self.ops[op]+=1
            if op=='Shr(Strict)':
                count=re.fullmatch(r'Constant\(Int\(I32\), (\d+)\)',a[1])
                need(t=='Int(U128)' and rt=='Int(I32)' and count and int(count[1])<128,
                     'unsupported or out-of-range shift')
                self.put(d,t,f'({x} >> {count[1]}u)');return
            need(lt==rt,'binary right operand type mismatch')
            if op in ('Add(Strict)','Sub(Strict)'):
                need((op,t) in [('Add(Strict)','Int(U128)'),('Sub(Strict)','Int(I128)')],
                     'unproved strict arithmetic operation')
                i,end=self.index(d);need(end==t,'wrong arithmetic result')
                builtin='__builtin_add_overflow' if op.startswith('Add') else '__builtin_sub_overflow'
                self.code.append(f'if ({builtin}({x}, {y}, &v{i})) {{ trap(); }}\nlive{i}=1u;');return
            self.put(d,'Bool',f'({x} '+{'Ge':'>=','Le':'<=','Gt':'>','Eq':'=='}[op]+f' {y})');return
        raise Unsupported('unknown/unsafe rvalue '+s)

    def emit(self,name,symbols):
        consumed=0;returns=0;pending=None
        for raw in self.body:
            if m:=re.fullmatch(r'DIRECT:(\d+)',raw):
                need(pending is None,'unpaired function marker');pending=int(m[1]);continue
            m=re.fullmatch(r'(\d+):(.*)',raw);need(m,'malformed output')
            dep,s=int(m[1]),m[2]
            arm=re.fullmatch(r'Arm\(\[(.*)\]\)',s)
            if s in ('Then','Else','EndCond','EndBlock','Default','EndSwitch') or arm:
                need(self.frames and dep==len(self.frames)-1 and pending is None,'crossed statement scopes')
                f,j,st=self.frames[-1]
                if s=='Then':
                    need(f=='cond' and st==0,'unexpected Then');self.frames[-1]=(f,j,1);continue
                if s=='Else':
                    need(f=='cond' and st==1,'unexpected Else');self.frames[-1]=(f,j,2);self.code.append('} else {');continue
                if arm:
                    need(f=='switch' and st>=0,'unexpected switch arm')
                    keys=split(arm[1]);need(keys and all(k.isdecimal() for k in keys),'switch keys')
                    cond=' || '.join(f'sw{j} == {constant("Int(U128)",int(k))}' for k in keys)
                    self.code.append(('if (' if st==0 else '} else if (')+cond+') {')
                    self.frames[-1]=(f,j,st+1); continue
                if s=='Default':
                    need(f=='switch' and st>0,'unexpected default');self.frames[-1]=(f,j,-1);self.code.append('} else {');continue
                self.frames.pop()
                if s=='EndBlock':
                    need(f=='block','not a block');self.code.append(f'end{j}: ;')
                else:
                    need((f,st,s) in [('cond',2,'EndCond'),('switch',-1,'EndSwitch')],'incomplete condition or switch')
                    self.code.append('}')
                continue
            need(dep==len(self.frames),'MIR depth mismatch');consumed+=1
            if pending is not None:need(s.startswith('Call('),'unpaired incoming callee')
            if s=='Block':
                j=self.serial;self.serial+=1;self.frames.append(('block',j,0))
            elif m:=re.fullmatch(r'Cond\((.*)\)',s):
                t,x=self.op(m[1]);need(t=='Bool','conditional operand type')
                self.code.append(f'if ({x}) {{');self.frames.append(('cond',None,0))
            elif m:=re.fullmatch(r'Switch\((.*)\)',s):
                t,x=self.op(m[1]);need(t=='Int(I128)','tested signed-wide switch')
                j=self.serial;self.serial+=1
                self.code.append(f'u128 sw{j}=(u128){x};')
                self.frames.append(('switch',j,0));self.ops['Switch']+=1
            elif m:=re.fullmatch(r'Exit\((\d+)\)',s):
                targets=[j for f,j,_ in self.frames[::-1] if f=='block']
                i=int(m[1]);need(i<len(targets),'unbound exit')
                self.code.append(f'goto end{targets[i]};')
            elif m:=re.fullmatch(r'Assign\((\d+), (.*)\)',s):
                self.assign(m[1],m[2])
            elif m:=re.fullmatch(r'Call\((\d+), Function\(ItemId \{ hash: (\d+) \}, \[\]\), \[(.*)\]\)',s):
                h=int(m[2]);need(pending==h and h in symbols and self.id!=h,'unverified original call')
                n,cap=symbols[h];args=[self.op(x) for x in split(m[3])]
                need(tuple(x[0] for x in args)==cap.args,'wrong callee arguments')
                self.put(m[1],cap.ret,n+'('+', '.join(x[1] for x in args)+')')
                pending=None;self.ops['Call']+=1
            elif m:=re.fullmatch(r'Return\((.*)\)',s):
                t,x=self.op(m[1]);need(self.ret==t and pending is None,'wrong return')
                self.code.append(f'return {x};');returns+=1
            else:
                raise Unsupported('unknown control/memory op '+s)
        need(consumed==self.n and not self.frames and pending is None and returns>0,'partial source body')
        used=set(re.findall(r'goto (end\d+);','\n'.join(self.code)))
        code=[i for i in self.code if not re.fullmatch(r'end\d+: ;',i) or i.split(':')[0] in used]
        init=[]
        for i in sorted(self.uses):
            if i<len(self.args):init.append(f'u8 live{i}=1;')
            else:
                t=self.types[i]
                need(t=='R' or t in NAME,'unused primitive unexpectedly reached')
                init+=['volatile R v%d;'%i if t=='R' else f'{NAME[t]} v{i};',f'u8 live{i} __attribute__((unused))=0;']
        args=', '.join(f'{NAME[t]} v{i}' for i,t in enumerate(self.args))
        return f'{NAME[self.ret]} {name}({args or "void"}) {{\n'+'\n'.join(init+code)+'\ntrap();\n}\n'


def compile_program(root,out,variant,replace_main=None,replace_layout=None):
    layout=Layout(replace_layout or (root/f'{variant}-layout.txt').read_text())
    records={}
    for fn in ('add','distance','sign'):
        b=Body((root/f'{variant}-{fn}.txt').read_text(),layout)
        need(b.id not in records,'duplicate helper identity');records[b.id]=('source_'+fn,b)
    m=Body(replace_main or (root/f'{variant}-main.txt').read_text(),layout)
    need(m.id not in records and m.args==() and m.ret=='Int(U8)','not a WASI status main')
    sources={}
    # Separate object files prevent optimizer propagation of the main's constants
    # through calls to actual Rattle-generated signed/unsigned functions.
    for k,(n,b) in records.items():
        sources[n]=HEADER+b.emit(n,{})
    prototypes=[]
    for nm,b in records.values():
        prototypes.append(f'{NAME[b.ret]} {nm}('+', '.join(NAME[t] for t in b.args)+');')
    sources['main']=HEADER+layout.c()+'\n'.join(prototypes)+'\n'+m.emit('rattle_lowered_main',records)
    if out is not None:
        for fn,src in sources.items():
            (out/f'{variant}-{fn}.c').write_text(src)
        (out/f'{variant}-geometry.c').write_text(layout.c_probe())
    return {'layout':{'size':layout.size,'align':layout.align,'order':layout.order,'offset':layout.offset,
                      'field_types':layout.ts},'main_ops':dict(m.ops),
            'helper_ops':{nm:dict(b.ops) for nm,b in records.values()}}


if __name__=='__main__':
    import json
    root,out=map(Path,sys.argv[1:])
    for v in ('original','mutant'):
        print(json.dumps(compile_program(root,out,v)))
