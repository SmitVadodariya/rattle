"""Explicit one-field over-alignment using K22's checked MIR block lowering."""
from pathlib import Path
import importlib.util
import sys
import re
import json

base=Path(__file__).resolve().parents[1]
p=base/'k22'/'lower.py'
spec=importlib.util.spec_from_file_location('k22_layout_cfg',p)
mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod
spec.loader.exec_module(mod)
Ty,split,need,Unsupported,PTR=mod.Ty,mod.split,mod.need,mod.Unsupported,mod.PTR
BYTE=Ty('Int(U8)')
ENTER=18098866507862808553
LEAVE=7110896757933255108


def layout(decl,source):
    m=re.fullmatch(r'definition=(\w+)::(\w+)\titem=(\d+)\ttyped=Type\(TypeDefinition \{ generics: Generics \{ parameter_count: 0, terms: \[\] \}, variants: \[\[Int\(U8\)\]\], repr: Repr \{ orders: \[\], discriminants: \[\], tag: None, align: (\d+), valid: None \}, hides_niche: false \}\)\n?',decl)
    need(m,'unsupported target record or untrusted declaration')
    a=int(m[4]);need(16<a<=4096 and a&(a-1)==0,'layout needs an exact supported explicit over-alignment')
    r=re.search(r'#\[repr\(align\((\d+)\)\)\]\n(?:pub )?struct '+m[2]+r' \{\n    (?:pub )?\w+: u8,\n\}',source)
    need(r and int(r[1])==a,'explicit source/MIR alignment disagree')
    return Ty('record',a,int(m[3])),a


def reset_body(blob,rec):
    h,t,*b=blob.splitlines()
    m=re.fullmatch(r'entry=[A-Za-z0-9_:]+\titem=(\d+)\tparameters=\[NonNull\]\tresult=Unit\tvariables=\[(.*)\]\tforeign=0',h)
    need(m and t==f'type_terms=[Named(ItemId {{ hash: {rec.identity} }}, [])]\ttype_parameter_count=0\tentry=Start',
         'callee not the closed borrowed-record ABI')
    need(b[1:]==['0:Return(Constant(Unit, 0))','total_statements=2'],'unsupported borrowed-record function body')
    v=re.fullmatch(r'0:Store\(Place \{ pointer: Copy\(0\), ty: Term\(0\), projections: \[Field\(0, (\d+)\)\] \}, Constant\(Int\(U8\), (\d+)\)\)',b[0])
    need(v and int(v[1])==0 and int(v[2])<=255,'not an in-range initialized field update')
    return int(m[1]),'void source_reset(volatile u8 *only_field) { *only_field = '+str(int(v[2]))+'u; }\n'


def rewrite(blob,reset):
    """Delete unused static-pointer assignment and unwrap one untargeted bare Block.
    Turn checked direct identity markers into the inherited typed Assign grammar.
    No value-producing logic, results, exits or memory operations are synthesized.
    """
    head,ty,*lines=blob.splitlines()
    need(lines[-1].startswith('total_statements='),'missing source body boundary')
    raw=lines[:-1]; physical=[];calls=[]; pending=None
    for line in raw:
        if m:=re.fullmatch(r'DIRECT:(\d+)',line):
            need(pending is None,'bad direct marker');pending=int(m[1]);continue
        m=re.fullmatch(r'(\d+):(.*)',line);need(m,'bad typed input line')
        d,s=int(m[1]),m[2]
        if n:=re.fullmatch(r'Call\((\d+), Function\(ItemId \{ hash: (\d+) \}, \[\]\), \[(.*)\]\)',s):
            cid=int(n[2])
            need(pending==cid and cid in {reset,ENTER,LEAVE},'unapproved direct target')
            pending=None; calls.append(cid)
            s=f'Assign({n[1]}, Bound({cid}, {n[3]}))'
        else:
            need(pending is None,'unpaired direct marker')
        physical.append((d,s))
    need(calls==[ENTER,reset,reset,LEAVE],'missing actual standard/runtime/library binding')
    start=next(i for i,v in enumerate(physical) if v==(0,'Block'))
    end=next(i for i,v in enumerate(physical) if v==(0,'EndBlock'))
    need(start<end and all(d>0 for d,_ in physical[start+1:end]),'bad outer record scope')
    stack=[0]
    for d,s in physical[start+1:end]:
        if s=='Block':stack.append(d)
        elif s=='EndBlock':
            need(stack and stack[-1]==d,'crossed Block');stack.pop()
        elif m:=re.fullmatch(r'Exit\((\d+)\)',s):
            n=int(m[1]);need(n<len(stack) and stack[-1-n]!=0,'would remove an actual exit target')
        else:
            need(s!='Loop' and not s.startswith('Switch('),'unresolved exit family')
    need(stack==[0],'unclosed nested Blocks')
    physical=physical[:start]+[(d-1,s) for d,s in physical[start+1:end]]+physical[end+1:]
    changed=[];dropped=[]
    for d,s in physical:
        if m:=re.fullmatch(r'Assign\((\d+), StaticPointer\(ItemId \{ hash: (\d+) \}\)\)',s):
            lid=m[1]
            need(all(not re.search(r'Copy\('+lid+r'\)',x) for _,x in physical),
                 'an actual static address is used')
            dropped.append((int(lid),int(m[2])))
        else:
            changed.append((d,s))
    need(len(dropped)==1,'changed original static provenance')
    return '\n'.join([head,ty,*[f'{d}:{s}' for d,s in changed],
                      'total_statements='+str(int(lines[-1].split('=')[1])-1-len(dropped))])+'\n',dropped


class Aligned(mod.Code):
    def __init__(self,blob,rec,reset):
        super().__init__(blob,rec,{})
        self.reset=reset
        self.address=set()
        self.mark=False

    def put(self,i,t,e):
        need(int(i) not in self.address,'an observed address local cannot be overwritten')
        super().put(i,t,e)
        if self.mark:self.address.add(int(i))
        self.mark=False

    def place(self,s):
        m=re.fullmatch(r'Place \{ pointer: (Copy\(\d+\)), ty: (.+), projections: (\[.*\]) \}',s)
        need(m,'not a checked place')
        pt,p=self.op(m[1]); t=self.ty(m[2])
        need(pt.kind in PTR and t==self.record,'no raw/foreign view of over-aligned storage')
        if m[3]=='[]':
            return t,f'record_view(regions, {p})',[]
        need(m[3]=='[Field(0, 0)]','unknown field/aligned projection')
        self.counts['Field']+=1
        return BYTE,f'byte_view(regions, {p})',[m[3]]

    def is_address(self,s):
        m=re.fullmatch(r'Copy\((\d+)\)',s)
        return m and int(m[1]) in self.address

    def rv(self,s):
        if m:=re.fullmatch(r'Construct\((Term\(\d+\)), 0, \[(.*)\]\)',s):
            t=self.ty(m[1]);a=[self.op(x) for x in split(m[2])]
            need(t==self.record and len(a)==1 and a[0][0]==BYTE,'only the initialized semantic byte field is constructed')
            self.counts['Construct']+=1
            return t,'(V){ .defined=1u, .bytes={(u8)'+a[0][1]+'.val} }'
        if m:=re.fullmatch(r'Intrinsic\(Addr, \[(Copy\(\d+\))\]\)',s):
            need(all(f=='slot' for f,_,_ in self.frames),'only original straight-line lexical observation')
            t,x=self.op(m[1]);need(t.kind in PTR,'Addr requires a live record pointer')
            self.mark=True;self.counts['Addr']+=1
            return Ty('Usize'),f'num(aligned_address(borrow(regions, {x})))'
        if m:=re.fullmatch(r'Binary\(Rem\(Strict\), Usize, (Copy\(\d+\)), Constant\(Usize, (\d+)\)\)',s):
            t,x=self.op(m[1]);size=int(m[2])
            need(t==Ty('Usize') and self.is_address(m[1]) and size==self.record.width,
                 'address may only be tested modulo witnessed record alignment')
            self.counts['AlignmentRemainder']+=1
            return Ty('Usize'),f'num({x}.val % {size}u)'
        if m:=re.fullmatch(r'Binary\(Eq, Usize, (.+)\)',s):
            a=split(m[1]);need(len(a)==2 and all(self.is_address(x) for x in a),'address equality requires two preserved provenance observations')
            x,y=[self.op(k)[1] for k in a];self.counts['AddressEquality']+=1
            return Ty('Bool'),f'num({x}.val == {y}.val)'
        if m:=re.fullmatch(r'Bound\((\d+), (.*)\)',s):
            h=int(m[1]);t,x=self.op(m[2])
            if h==self.reset:
                need(t.kind in PTR,'call requires aligned borrowed lexical object')
                self.code.append(f'source_reset(borrow(regions, {x}));');self.counts['ResetCall']+=1
                return Ty('Unit'),'num(0u)'
            if h==ENTER:
                need(t==Ty('Unit') and m[2]=='Constant(Unit, 0)','wrong std entry ABI')
                self.code.append('start_real_stdout();');self.counts['RealEnter']+=1
                return Ty('Unit'),'num(0u)'
            if h==LEAVE:
                need(t==BYTE,'wrong std leave ABI')
                self.counts['RealLeave']+=1
                return BYTE,f'num(leave_real_stdout({x}.val))'
            raise Unsupported('unapproved callee')
        need(not any(self.is_address(x) for x in re.findall(r'Copy\(\d+\)',s)),
             'address exposure outside alignment/equality tests')
        return super().rv(s)


def make(root,out,decl=None,body=None,reset_mut=None):
    rec,alignment=layout(decl or (root/'layout.txt').read_text(),(root/'proved-lib.rt').read_text())
    id,reset=reset_body(reset_mut or (root/'reset.txt').read_text(),rec)
    canonical,dead=rewrite(body or (root/'main.txt').read_text(),id)
    caller=Aligned(canonical,rec,id)
    lowered=caller.emit('original_observer')
    h=(Path(__file__).parent/'aligned.h').read_text()
    cfg=f'#define ALIGN {alignment}u\n'+h
    if out is not None:
        (out/'observer.c').write_text(cfg+'\n'+lowered+'\nu8 rattle_lowered_main(void){return (u8)original_observer().val;}\n')
        (out/'reset.c').write_text('typedef __UINT8_TYPE__ u8;\n'+reset)
        (out/'alignment-check.c').write_text(f'#define ALIGN {alignment}u\n'+(Path(__file__).parent/'alignment-check.c').read_text())
        (out/'geometry.c').write_text(cfg+'\n'+'''__attribute__((export_name("size"))) unsigned geom_size(void){return sizeof(Line);}
__attribute__((export_name("alignment"))) unsigned geom_alignment(void){return _Alignof(Line);}
__attribute__((export_name("field"))) unsigned geom_field(void){return __builtin_offsetof(Line,count);}
''')
    return {'size':alignment,'alignment':alignment,'field_offset':0,
            'counts':dict(caller.counts),'unused_static_pointer':dead}
