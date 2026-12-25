"""K41: bounded lowering of official K40 listall::main MIR; K38 Option ABI is sealed."""
from pathlib import Path
import copy
import sys,json,hashlib,struct,importlib.util,platform,subprocess
H=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('k39_wire',H/'k39/build.py'); w=importlib.util.module_from_spec(s);s.loader.exec_module(w)
need=w.need; K=w.K; op=w.op; u=w.u; get=lambda i:op(0x20,i); put=lambda i:op(0x21,i)
HEADER={'kind':'source-only','name':'listall::main','item':'5209923313332352725','variables':21,'terms':2,'result':'u8','target_authorized':False}
TERMS=[{'type':'u8'},{'named':'17723169604853152851','args':[0]}]; OPTION={'term':1}; LENT='1549270813374433682'
NONE=b'';END=bytes([11]); IF=bytes([4,64]); ELSE=bytes([5]); TRAP=bytes([0]); G=op(0x23,0); GS=op(0x24,0)
def fields(o,*ks):need(isinstance(o,dict) and set(o)==set(ks),'unexpected MIR fields '+str(o)[:80]);return o
def nat(v,hi):
    need(type(v) is int and 0<=v<=hi,'integer outside admitted bounds');return v
def tree(rows):
    r=iter(rows); cur=next(r,None);tot=0
    def eat():
        nonlocal cur
        old=cur;cur=next(r,None);return old
    def walk(stop):
        nonlocal tot
        out=[]
        while cur is not None and cur.get('op') not in stop:
            x=eat();q=x['op'];tot+=1;need(tot<=512,'statement budget')
            if q in ('block','loop'):
                fields(x,'op');y=walk({'end_'+q});fields(eat(),'op');out.append((x,y))
            elif q=='cond':
                fields(x,'op','test');a=walk({'else'});fields(eat(),'op');b=walk({'end_cond'});fields(eat(),'op');out.append((x,a,b))
            elif q=='switch':
                fields(x,'op','test');arms=[]
                while cur is not None and cur.get('op')=='arm':
                    arm=fields(eat(),'op','keys');keys=arm['keys'];need(len(keys)>0,'empty case')
                    arms.append((keys,walk({'arm','default'})))
                need(cur is not None and fields(cur,'op')['op']=='default','missing default');eat()
                other=walk({'end_switch'});fields(eat(),'op');out.append((x,arms,other))
            else:out.append((x,))
        return out
    result=walk(set());return result,tot
class Lower:
 def __init__(self,rows,trace):
    head=rows[0];need(head==HEADER,'foreign or stale header');self.locals=[r['local'] for r in rows if set(r)=={'local'}]
    terms=[r['term'] for r in rows if set(r)=={'term'}];need(terms==TERMS,'unsupported term layout')
    self.types=[self.ty(x) for x in self.locals]
    need(head['variables']==len(self.types),'wrong variable count')
    offset=1+len(terms)+len(self.locals);need(rows[1:offset]==[{'term':v} for v in terms]+[{'local':v} for v in self.locals],'unexpected declarations')
    self.ast,n=tree(rows[offset:-1]);need(rows[-1]=={'complete':n},'statement count')
    self.t=len(self.types);self.trace=trace;self.flags={}
 def ty(self,t):
    if t==OPTION:return 'option'
    if t in ('nonnull','raw_pointer'):return 'opaque' # only permitted as unused declared locals
    need(t in ('u8','u16','bool','unit','uword','u32'),'unsupported type');return t
 def operand(self,o):
    if set(o)=={'copy'}:
        i=nat(o['copy'],len(self.types)-1);need(self.types[i]!='opaque','no pointer reads');return get(i),self.types[i]
    c=fields(fields(o,'const')['const'],'type','bits');t=self.ty(c['type']); hi={'u8':255,'u16':65535,'bool':1,'unit':0,'u32':4294967295,'uword':4294967295};need(t in hi,'constant type');v=nat(c['bits'],hi[t]);return K(v if v<2**31 else v-2**32),t
 def want(self,o,t):
    b,actual=self.operand(o);need(actual==t,'operand type '+str((actual,t)));return b
 def rv(self,v):
    q=v['op']
    if q=='operand':fields(v,'op','value');return self.operand(v['value'])
    if q=='construct':
        fields(v,'op','variant','type','args');need(self.ty(v['type'])=='option','aggregate scope');a=v['args'];i=nat(v['variant'],1);need(len(a)==i,'Option arity');return (K(0) if not i else self.want(a[0],'u8')+K(1)+b'\x6a'),'option'
    if q=='variant_of':fields(v,'op','base');return self.want(v['base'],'option')+b'\x45\x45','u32'
    if q=='extract':
        fields(v,'op','variant','field','base');need(v['variant']==1 and v['field']==0,'Option field')
        x=self.want(v['base'],'option');return x+op(0x22,self.t)+b'\x45'+IF+TRAP+END+get(self.t)+K(1)+b'\x6b','u8'
    if q in ('truncating_cast','cast'):
        fields(v,'op','from','to','value');f=self.ty(v['from']);t=self.ty(v['to']);need(f=='u16' and t=='u8','unsupported cast');x=self.want(v['value'],f)
        if q=='truncating_cast':return x+K(255)+b'\x71',t
        return x+op(0x22,self.t)+K(255)+b'\x4b'+IF+TRAP+END+get(self.t),t
    if q in ('lt','eq','ne','le','gt','ge','add_strict'):
        fields(v,'op','type','lhs','rhs');t=self.ty(v['type']);need(t in ('u8','u16','bool','uword','u32'),'operand width')
        x=self.want(v['lhs'],t)+self.want(v['rhs'],t)
        if q=='add_strict':
            need(t in ('u8','u16'),'strict addition width');return x+b'\x6a'+op(0x22,self.t)+K(255 if t=='u8' else 65535)+b'\x4b'+IF+TRAP+END+get(self.t),t
        return x+bytes([{'lt':0x49,'eq':0x46,'ne':0x47,'le':0x4d,'gt':0x4b,'ge':0x4f}[q]]),'bool'
    raise ValueError('unsupported rvalue '+q)
 def seq(self,items,labels=()):
    c=b''
    for item in items:
        x,*children=item;q=x['op']
        if q=='assign':
            fields(x,'op','dst','value');i=nat(x['dst'],len(self.types)-1);a,t=self.rv(x['value']);need(self.types[i]==t,'assignment type '+str((i,t,self.types[i])));c+=a+put(i)
        elif q=='direct_call':
            fields(x,'op','callee','dst','args','generic_args');i=nat(x['dst'],len(self.types)-1)
            need(x['callee']==LENT and x['generic_args']==[] and len(x['args'])==1 and self.types[i]=='option','unbound callee or signature');arg=self.want(x['args'][0],'option')
            if self.trace:
                c+=arg+op(0x22,self.t)+op(0x10,4)+put(i)
                c+=G+K(1024)+b'\x4f'+IF+TRAP+END
                c+=K(4096)+G+K(2)+b'\x74\x6a'+get(self.t)+get(i)+K(16)+b'\x74\x72\x36\x02\x00'+G+K(1)+b'\x6a'+GS
            else:c+=arg+op(0x10,4)+put(i)
        elif q in ('block','loop'):
            c+=bytes([2 if q=='block' else 3,64])+self.seq(children[0],(True,)+labels)+(op(0x0c,0) if q=='loop' else b'')+END
        elif q=='cond':
            c+=self.want(x['test'],'bool')+IF+self.seq(children[0],(False,)+labels)+ELSE+self.seq(children[1],(False,)+labels)+END
        elif q=='switch':
            test,ty=self.operand(x['test']);need(ty in ('bool','u8','u16','u32','uword'),'switch type')
            arms,otherwise=children;need(len(arms)<=8,'switch budget');seen=set();opening=0
            # MIR operand has no side effects; re-read until a matching arm.
            for keys,sub in arms:
                for ix,k in enumerate(keys):
                    nat(k,{'bool':1,'u8':255,'u16':65535,'uword':2**32-1,'u32':2**32-1}[ty]);need(k not in seen,'duplicate switch case');seen.add(k)
                    c+=test+K(k if k<2**31 else k-2**32)+b'\x46'+(b'\x72' if ix else b'')
                opening+=1;c+=IF+self.seq(sub,(False,)*opening+labels)+ELSE
            c+=self.seq(otherwise,(False,)*opening+labels)+END*opening
        elif q=='exit':
            fields(x,'op','depth');targets=[i for i,v in enumerate(labels) if v];d=nat(x['depth'],len(targets)-1);c+=op(0x0c,targets[d])
        elif q=='return':fields(x,'op','value');c+=self.want(x['value'],'u8')+b'\x0f'
        elif q=='unreachable':fields(x,'op');c+=TRAP
        else:raise ValueError('unsupported statement '+q)
    return c
 def build(self,base):
    need(w.sha(base)==w.WASM,'wrong K38 ABI');p=8;sec={};custom=[]
    while p<len(base):
        k=base[p];n,p=w.read_u(base,p+1);chunk=base[p:p+n];p+=n
        if k==0:custom.append(chunk)
        else:need(k not in sec,'duplicate section');sec[k]=chunk
    need(set(sec)=={1,3,5,7,10} and sec[7]==b'\x01\x04lent\x00\x04','K38 ABI');nt=w.read_u(sec[1],0)[0];nf=w.read_u(sec[3],0)[0]
    sec[1]=w.addvec(sec[1],[b'\x60\x00\x01\x7f']+([b'\x60\x01\x7f\x01\x7f'] if self.trace else []))
    sec[3]=w.addvec(sec[3],[u(nt)]+([u(nt),u(nt+1)] if self.trace else []))
    names=['main']+(['trace_len','trace_at'] if self.trace else [])
    sec[7]=w.addvec(sec[7],[w.export(n,nf+i) for i,n in enumerate(names)])
    c=(K(0)+GS if self.trace else b'')+self.seq(self.ast)+TRAP
    body=[w.body(self.t+1,c)]
    if self.trace:
        sec[6]=b'\x01\x7f\x01'+K(0)+END
        at=get(0)+G+b'\x4f'+IF+TRAP+END+K(4096)+get(0)+K(2)+b'\x74\x6a\x28\x02\x00'
        body.extend((w.body(0,G),w.body(0,at)))
    sec[10]=w.addvec(sec[10],body)
    return base[:8]+b''.join(bytes([k])+u(len(v))+v for k,v in sorted(sec.items()))+b''.join(b'\x00'+u(len(v))+v for v in custom)

def main(dest):
    dest.mkdir(parents=True,exist_ok=False)
    k40=w.zip_read(H/'k40/evidence/original.zip','7dd872d633f3d732b30dc89528a3e8eb4644d4f93cac9f85beda7a25382448f5')
    k37=w.zip_read(H/'k37/evidence/native.zip',w.ARCHIVE)
    hosts=[w.zip_read(H/f'k38/evidence/{h}.zip',d).read('dual.wasm') for h,d in w.HOST_ZIPS.items()];need(hosts[0]==hosts[1],'K38 host mismatch');base=hosts[0]
    k39=w.zip_read(H/'k39/evidence/x86_64.zip','4e5e27b1fe90f45fca60e80d116ee74e25d45e9fbc9b044b024a6044d7b6a8ba')
    source_obs=json.loads(k39.read('observations.json'))
    (dest/'source-observations.json').write_text(json.dumps({k:source_obs[k] for k in ('exact','wrong')},separators=(',',':'))+'\n')
    original={}
    for label,(rc,sh,mh,eh) in w.ORACLES.items():
        mir=k40.read(label+'-wrapper.mir');typed=k40.read(label+'.jsonl')
        need(w.sha(mir)==mh and mir==k37.read(label+'-wrapper.mir'),'wrong original compiler input')
        need(k40.read(label+'.status')==b'0\n' and not k40.read(label+'.stderr'),'typed exporter did not succeed')
        need(k37.read(label+'.interp.status')==f'returned {rc}\n'.encode() and k37.read(label+'.native.status')==f'{rc}\n'.encode(),'bad upstream oracle')
        rows=[json.loads(l) for l in typed.splitlines()];original[label]=rows
        (dest/(label+'.mir')).write_bytes(mir);(dest/(label+'.jsonl')).write_bytes(typed)
        for name,trace in [('plain',False),('trace',True)]:
            (dest/f'{label}-{name}.wasm').write_bytes(Lower(rows,trace).build(base))
        if platform.machine()=='x86_64':
            elf=k37.read(label+'.native.elf');need(w.sha(elf)==eh,'wrong native ELF')
            ep=dest/(label+'.elf');ep.write_bytes(elf);ep.chmod(0o700)
            res=subprocess.run([str(ep.resolve())],capture_output=True,timeout=10);need((res.returncode,res.stdout,res.stderr)==(rc,b'',b''),'native run disagrees')
            (dest/(label+'.native-run.json')).write_text(json.dumps({'exit':res.returncode,'stdout_hex':res.stdout.hex(),'stderr_hex':res.stderr.hex(),'sha256':eh})+'\n')
    # Diagnostic mutations of the *typed* tree, never described as upstream programs.
    by_name={};reject={}
    def mutated(label, edits,should_pass):
        rows=copy.deepcopy(original['exact'])
        for ind,path,value in edits:
            t=rows[ind];p=path.split('.')
            for k in p[:-1]:t=t[int(k) if k.isdigit() else k]
            k=p[-1];key=int(k) if k.isdigit() else k
            need(t[key]!=value,'no-op test mutation');t[key]=value
        by_name[label]=edits
        try:b=Lower(rows,True).build(base)
        except ValueError as e:
            if should_pass:raise
            reject[label]=str(e);return
        need(should_pass,'accepted invalid mutation '+label);(dest/(label+'.wasm')).write_bytes(b)
    lhs='value.rhs.const.bits'
    def index(op):
        a=[i for i,r in enumerate(original['exact']) if op(r)];need(len(a)==1,'ambiguous original mutation anchor');return a[0]
    def assign(dst,op):
        return index(lambda r:r.get('op')=='assign' and r['dst']==dst and r['value']['op']==op)
    loop,step,init=assign(6,'lt'),assign(1,'add_strict'),assign(1,'operand')
    first,second=assign(4,'eq'),assign(10,'eq')
    for label,edits in [('no_iter',[(loop,lhs,0)]),('stride',[(step,lhs,2)]),('first_miss',[(first,lhs,0)]),('changed_result',[(index(lambda r:r.get('op')=='assign' and r['dst']==0 and r['value']['value']['const']['bits']==27),'value.value.const.bits',45)]),('cast_fault',[(loop,lhs,258)]),('overflow_fault',[(init,'value.value.const.bits',250),(step,lhs,65535)])]:mutated(label,edits,True)
    ca=index(lambda r:r.get('op')=='direct_call' and r['dst']==7)
    ex=next(i for i,r in enumerate(original['exact']) if r.get('op')=='exit')
    for label,edits in [('foreign_callee',[(ca,'callee','1')]),('out_of_scope_exit',[(ex,'depth',99)]),('ill_typed_comparison',[(first,'value.rhs.const.type','u16')]),('out_of_bounds_local',[(step,'dst',99)]),('pointer_read',[(second,'value.lhs.copy',13)]),('unknown_opcode',[(step,'value.op','foreign_op')]),('wrong_option_layout',[(2,'term.named','123')])]:mutated(label,edits,False)
    (dest/'mutations.json').write_text(json.dumps({'edits':by_name,'refusals':reject},indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
