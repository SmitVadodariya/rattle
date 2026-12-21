"""Typed wire V2: sealed direct-call closure + homogeneous byte record/array.
This consumes structured compiler packets; no MIR pretty text is parsed or rebuilt.
The measured K22 region ABI is reused, with genuine producer linked out of line.
"""
from pathlib import Path
from collections import Counter
from typing import NamedTuple
import importlib.util
import sys
import re
import json

BASE=Path(__file__).resolve().parents[1]
sp=importlib.util.spec_from_file_location('k25_wire_integrity',BASE/'k25'/'wire_v1.py')
ww=importlib.util.module_from_spec(sp);sys.modules[sp.name]=ww
sp.loader.exec_module(ww)
need,keys,j,integer,digest,Refused=ww.need,ww.keys,ww.j,ww.integer,ww.digest,ww.Refused
TARGET=ww.TARGET
PRIMS={'unit','bool','u8','u32','uword','nonnull','raw_pointer'}
PTR={'nonnull','raw_pointer'}
BYTE='u8'


class T(NamedTuple):
    kind:str
    n:int=0
    i:str=''


def freeze(record,f):
    return {k:f(k,v) for k,v in record.items()}


def id_(v):
    need(type(v) is str and re.fullmatch(r'[1-9][0-9]{0,19}',v) and int(v)<1<<64,'invalid typed item identity')
    return v


def packet(data,kind):
    need(type(data)is bytes and 0<len(data)<=131072 and data.endswith(b'\n'),'bounded ASCII packet required')
    try: lines=data.decode('ascii').split('\n')[:-1]
    except UnicodeDecodeError as e: raise Refused('non-ASCII machine packet') from e
    need(3<=len(lines)<=1200 and all(lines),'nonempty complete machine records')
    h=j(lines[0])
    common='wire version target pointer_bits byte_order kind name item_id'
    keys(h,common+(' result locals terms' if kind=='function' else ' align_request tagged order'))
    need(h['wire']=='rattle.typed-mir' and type(h['version'])is int and h['version']==2 and h['kind']==kind,
         'unknown v2 version/kind')
    need((h['target'],h['pointer_bits'],h['byte_order'])==(TARGET,32,'little') and type(h['pointer_bits'])is int,
         'target identity mismatch')
    need(type(h['name'])is str and len(h['name'])<=128 and re.fullmatch(r'[A-Za-z0-9_]+(?:::[A-Za-z0-9_]+)+',h['name']),
         'invalid symbol spelling')
    id_(h['item_id'])
    done=integer(keys(j(lines[-1]),'complete')['complete'],512)
    need(done>0,'invalid footer')
    return h,[j(s) for s in lines[1:-1]],done


def representation(data):
    h,items,n=packet(data,'layout')
    need(type(h['align_request'])is int and h['align_request']==1 and h['tagged'] is False
         and h['order']=='implicit-byte-order','unsupported layout representation')
    need(n==len(items) and 1<=n<=16 and all(keys(v,'field')['field']==BYTE for v in items),'not an untagged byte record')
    return T('record',n,h['item_id'])


def manifest(reg,v,parts):
    keys(reg,'schema version target upstream compiler_sha256 compiler_archive_sha256 typed_exporter_elf_sha256 typed_exporter_source_sha256 cases')
    need(reg['schema']==ww.REGISTRY and type(reg['version'])is int and reg['version']==2 and
         (reg['target'],reg['upstream'],reg['compiler_sha256'],reg['compiler_archive_sha256'])==
         (TARGET,ww.COMMIT,ww.COMPILER,ww.COMPILER_ARCHIVE),'wrong trusted producer/target')
    for k in ('typed_exporter_elf_sha256','typed_exporter_source_sha256'):
        need(type(reg[k])is str and re.fullmatch(r'[0-9a-f]{64}',reg[k]),'malformed producer digest')
    need(type(v)is str and re.fullmatch(r'[a-z][a-z0-9_]{0,47}',v) and type(reg['cases'])is dict and
         1<=len(reg['cases'])<=32 and v in reg['cases'],'unlisted closed call graph')
    chosen=keys(reg['cases'][v],
        'app_packet producer_packet layout_packet app_packed_mir records_packed_mir app_source records_source native_status interpreter_status')
    need(set(chosen)==set(parts),'incomplete trust closure')
    for k,n in chosen.items():
        need(type(parts[k])is bytes and digest(parts[k])==n,k+' integrity mismatch')


def type_entry(x):
    if type(x)is str:
        need(x in PRIMS,'unknown primitive wire type')
        return x
    return integer(keys(x,'term')['term'],31)


class Function:
    def __init__(self,data,record):
        h,content,self.n=packet(data,'function')
        self.id=h['item_id'];self.name=h['name']
        m=integer(h['terms'],32);local=integer(h['locals'],96)
        need(local and len(content)>m+local,'incomplete typed body declaration')
        self.terms=[keys(x,'term')['term'] for x in content[:m]]
        self.record=record
        self.types=[self.ty(keys(x,'local')['local']) for x in content[m:m+local]]
        self.result=self.ty(h['result'])
        self.body=content[m+local:]
        self.frames=[]
        self.regions=0
        self.mark=0
        self.code=[]
        self.counts=Counter()

    def member(self,i):
        need(i<len(self.terms),'unknown typed compiler term')
        p=self.terms[i]
        need(type(p)is dict and len(p)==1,'bad typed term')
        return p

    def ty(self,x):
        a=type_entry(x)
        if type(a)is str: return T(a,1 if a==BYTE else 0)
        t=self.member(a)
        if 'type' in t:
            b=type_entry(t['type'])
            need(type(b)is str,'recursive/ambiguous type alias')
            return self.ty(b)
        if 'named' in t:
            need(id_(t['named'])==self.record.i,'unbound record type identity')
            return self.record
        if 'array' in t:
            b=t['array'];need(type(b)is list and len(b)==2,'array type/extent arguments')
            e=self.member(integer(b[0],31));n=self.member(integer(b[1],31))
            need(keys(e,'type')['type']==BYTE,'nonbyte element')
            m=integer(keys(n,'extent')['extent'],16);need(m>0,'zero extent')
            return T('array',m)
        raise Refused('unknown term kind')

    def local(self,x):
        i=integer(x,95);need(i<len(self.types),'unknown formal local')
        return i,self.types[i]

    def op(self,x):
        need(type(x)is dict,'untyped operand shape')
        if 'copy' in x:
            i,t=self.local(keys(x,'copy')['copy'])
            return t,f'require(v[{i}])'
        c=keys(keys(x,'const')['const'],'bits type')
        t=self.ty(c['type']);limits={'unit':0,'bool':1,'u8':255,'u32':ww.WORD,'uword':ww.WORD}
        need(t.kind in limits,'constant type unsupported')
        n=integer(c['bits'],limits[t.kind])
        return t,f'num({n}u)'

    def set(self,dst,v):
        i,t=self.local(dst);actual,e=v
        need(t==actual or (t.kind in PTR and actual.kind in PTR),'local assignment type mismatch')
        self.code.append(f'v[{i}] = {e};')

    def place(self,x):
        p=keys(x,'local type project')
        _,t0=self.local(p['local']);t=self.ty(p['type'])
        need(t0.kind in PTR and t.n>0,'nonpointer/unsized place')
        e=f'require(v[{p["local"]}])'
        kind={'record':2,'array':3,'u8':1}[t.kind]
        q=p['project'];need(type(q)is list and len(q)<=1,'projection depth unsupported')
        if not q:
            raw=int(t0.kind=='raw_pointer')
            return t,f'place(regions, {e}, 0u, {t.n}u, {kind}u, 0u, {raw}u)'
        need(type(q[0])is dict,'unknown projection')
        if 'field' in q[0]:
            need(t.kind=='record','field on non-record')
            i=integer(keys(q[0],'field')['field'],t.n-1,'field outside declared record')
            off=f'{i}u';self.counts['field']+=1
        else:
            need(t.kind=='array','element on non-array')
            m,i=self.op(keys(q[0],'element')['element'])
            need(m.kind=='uword','array needs a target-width index')
            off=f'ai({i}.val, {t.n}u)';self.counts['element']+=1
        return T(BYTE,1),f'place(regions, {e}, {off}, {t.n}u, {kind}u, 1u, 0u)'

    def value(self,v):
        need(type(v)is dict and type(v.get('op'))is str,'missing value operation')
        op=v['op'];self.counts[op]+=1
        if op=='operand':
            return self.op(keys(v,'op value')['value'])
        if op=='construct':
            c=keys(v,'op type args');t=self.ty(c['type'])
            need(t==self.record and type(c['args'])is list and len(c['args'])==t.n,'incompatible constructor extent')
            ops=[self.op(x) for x in c['args']]
            need(all(t.kind==BYTE for t,_ in ops),'heterogeneous source field')
            return t,'(V){ .defined=1u, .bytes={'+', '.join(f'(u8){x}.val' for _,x in ops)+'} }'
        if op in ('address_of','load'):
            t,e=self.place(keys(v,'op place')['place'])
            if op=='address_of':return T('nonnull'),e
            return t,f'rd(regions, {e}, {t.n}u, {int(t.kind in ("record","array"))}u)'
        if op=='cast':
            z=keys(v,'op from to value')
            s,e=self.op(z['value'])
            need(s==self.ty(z['from']) and s.kind in ('uword','bool') and self.ty(z['to']).kind==BYTE,'unsupported typed cast')
            return T(BYTE,1),f'num((u8){e}.val)'
        if op in ('add_strict','add_wrap','lt','ne'):
            x=keys(v,'op type lhs rhs');t=self.ty(x['type']);a,l=self.op(x['lhs']);b,r=self.op(x['rhs'])
            need(a==b==t,'binary types differ')
            u,w=l+'.val',r+'.val'
            if op=='add_strict':
                need(t.kind==BYTE,'sized strict add unsupported')
                return t,f'num(strict8({u}, {w}))'
            if op=='add_wrap':
                need(t.kind=='uword','wrong word arithmetic')
                return t,f'num({u} + {w})'
            need(t.kind in ('uword',BYTE),'unsupported comparator')
            return T('bool'),f'num({u} '+{'lt':'<','ne':'!='}[op]+f' {w})'
        raise Refused('unsupported typed operation')

    def serial(self):
        x=self.mark;self.mark+=1;return x

    def emit(self,expected,symbols):
        count=0;return_seen=False
        for n in self.body:
            need(type(n)is dict and type(n.get('op'))is str,'untyped statement')
            op=n['op']
            if op in ('end_storage','end_block','end_loop','else','end_cond'):
                keys(n,'op')
                need(self.frames,'unbalanced scope terminator')
                f,i,k=self.frames[-1]
                if op=='else':
                    need(f=='cond' and not k,'unexpected else')
                    self.frames[-1]=(f,i,True);self.code.append('} else {')
                    continue
                need(op=='end_'+f,'crossed scopes')
                self.frames.pop()
                if f=='storage':self.code.append(f'regions[{i}].live=0u;')
                elif f=='block':self.code.append(f'end{i}: ;')
                elif f=='loop':self.code.append(f'goto top{i};')
                else:
                    need(k,'missing branch arm');self.code.append('}')
                continue
            count+=1
            need(count<=512 and len(self.frames)<=16,'excess control extent')
            self.counts['stmt_'+op]+=1
            if op=='storage':
                z=keys(n,'op dst type')
                need(all(f=='storage' for f,_,_ in self.frames),'unproved inner lifetime')
                i=self.regions;self.regions+=1;t=self.ty(z['type'])
                need(i<8 and t.n>0,'unsupported allocation width/count')
                kind={'record':2,'array':3,'u8':1}[t.kind]
                self.frames.append(('storage',i,None))
                self.code.append(f'regions[{i}]=(Region){{.len={t.n}u,.layout={kind}u,.live=1u}};')
                self.set(z['dst'],(T('nonnull'),f'ptr({i}u,0u,{t.n}u,{kind}u)'))
            elif op in ('block','loop'):
                keys(n,'op');i=self.serial();self.frames.append((op,i,None))
                if op=='loop': self.code.append(f'top{i}: if (budget--==0u) die();')
            elif op=='cond':
                t,e=self.op(keys(n,'op test')['test']);need(t.kind=='bool','conditional needs Bool')
                self.frames.append(('cond',None,False));self.code.append(f'if ({e}.val) {{')
            elif op=='exit':
                d=integer(keys(n,'op depth')['depth'],15)
                targets=[(j,f,i) for j,(f,i,_) in enumerate(self.frames) if f in ('block','loop')][::-1]
                need(d<len(targets),'unbound structured exit')
                j,f,i=targets[d]
                need(all(z[0]!='storage' for z in self.frames[j+1:]),'jump crosses storage lifetime')
                self.code.append(f'goto {"end" if f=="block" else "top"}{i};')
            elif op=='assign':
                z=keys(n,'op dst value');self.set(z['dst'],self.value(z['value']))
            elif op=='store':
                z=keys(n,'op place value');t,p=self.place(z['place']);a,x=self.op(z['value'])
                need(t==a,'typed store mismatch')
                self.code.append(f'wr(regions, {p}, {x}, {t.n}u, {int(t.kind in ("record","array"))}u);')
            elif op=='direct_call':
                z=keys(n,'op dst callee args generic_args');cid=id_(z['callee'])
                need(z['args']==[] and z['generic_args']==[] and cid!=self.id and cid in symbols,
                     'foreign/unbound or unsupported call identity')
                fn,ret=symbols[cid]
                self.set(z['dst'],(ret,f'{fn}()'))
            elif op=='return':
                t,x=self.op(keys(n,'op value')['value'])
                need(t==self.result and (t==self.record or t.kind==BYTE),'escaping or mistyped return')
                self.code.append('return '+x+';')
                return_seen=True
            else: raise Refused('unrecognized typed statement')
        need(count==self.n and not self.frames and return_seen,'missing type or whole-function completion')
        used=set(re.findall(r'goto (end\d+);','\n'.join(self.code)))
        code=[k for k in self.code if not re.fullmatch(r'end\d+: ;',k) or k.split(':')[0] in used]
        return f'V {expected}(void){{\n V v[{len(self.types)}]={{0}}; Region regions[8]={{0}}; unsigned budget __attribute__((unused))=1024u;\n (void)regions;\n'+'\n'.join(code)+'\n die();\n}\n'


def close(pieces):
    record=representation(pieces['layout_packet'])
    producer=Function(pieces['producer_packet'],record)
    main=Function(pieces['app_packet'],record)
    need(producer.id!=main.id and producer.result==record and main.result.kind==BYTE,'invalid closed call-graph result types')
    pcs=producer.emit('rooted_record_producer',{})
    app=main.emit('rooted_aggregate_entry',{producer.id:('rooted_record_producer',producer.result)})
    abi=(BASE/'k22'/'abi.h').read_text()
    abi=re.sub(r'^static ', 'static __attribute__((unused)) ',abi,flags=re.M)
    fs=' '.join(f'u8 field_{i};' for i in range(record.n))
    geometry='typedef struct { '+fs+' } private_record;\n'
    geometry+=f'_Static_assert(sizeof(private_record)=={record.n} && _Alignof(private_record)==1,"admitted byte-record C layout");\n'
    geometry+='\n'.join(f'_Static_assert(__builtin_offsetof(private_record,field_{i})=={i},"physical field offset");' for i in range(record.n))+'\n'
    return {'producer.c':abi+geometry+pcs,
            'app.c':abi+geometry+'\nextern V rooted_record_producer(void);\n'+app+
                    'u8 rattle_lowered_main(void){return (u8)rooted_aggregate_entry().val;}\n'},{
              'size':record.n,'align':1,'record_id':record.i,'callee_id':producer.id,'caller_id':main.id,
              'producer':dict(producer.counts),'app':dict(main.counts)}


def admit_and_lower(reg,case,parts):
    manifest(reg,case,parts)
    # MIR's default-placement flags cannot distinguish this source repr(C)
    # from every implicit Rust layout. Bind the explicit source declaration
    # (not human MIR or a text rendering of typed data) to the sealed type.
    h,_,_=packet(parts['layout_packet'],'layout')
    name=h['name'].split('::')[-1]
    try: src=parts['records_source'].decode('ascii')
    except UnicodeDecodeError as e: raise Refused('unreviewed source declaration encoding') from e
    witness=re.search(r'#\[repr\(C\)\]\n(?:pub )?struct '+re.escape(name)+r' \{\n((?:    (?:pub )?\w+: u8,\n)+)\}',src)
    need(witness and witness[1].count('\n')==representation(parts['layout_packet']).n,
         'explicit matching C byte-record source witness required')
    return close(parts)
