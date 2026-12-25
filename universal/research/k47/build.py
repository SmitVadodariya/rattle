"""K47: signed scalar helper and exact fault packets, official typed MIR only."""
from pathlib import Path
import importlib.util,json,sys,platform,subprocess,copy
R=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('k45',R/'k45/build.py');prev=importlib.util.module_from_spec(s);s.loader.exec_module(prev)
k=prev.k;w=prev.w;need=k.need;K=k.K;op=k.op;get=k.get;put=k.put;u=w.u;IF=k.IF;END=k.END;G=k.G;GS=k.GS;TRAP=k.TRAP
PIN='5922dd4d213d7d6b0d7d1f967145d78a9542dbb5848b7b276153517fa7298179'
def bounds(t):
    need(t in ('i8','i16'),'not signed fixed width');b=8 if t=='i8' else 16;return -(1<<(b-1)),(1<<(b-1))-1,b
def signed_bits(bits,n):
    k.nat(bits,(1<<n)-1);return bits-(1<<n) if bits&(1<<(n-1)) else bits
def range_guard(local,ty):
    lo,hi,_=bounds(ty);return get(local)+K(lo)+b'\x48'+get(local)+K(hi)+b'\x4a\x72'
def checked(code,local,ty):
    return code+put(local)+range_guard(local,ty)+IF+TRAP+END+get(local)
class Signed(k.Lower):
    def __init__(self,rows,pin,hp,trace):
        h=rows[0];need(h==pin and h['kind']=='source-only' and h['target_authorized'] is False and h['terms']==0,'unbound signed packet')
        self.is_helper=h==hp;self.helper=hp['item'];params=['i8','i16'] if self.is_helper else []
        self.signature=(params,'i16' if self.is_helper else 'u8');need(h['result']==self.signature[1],'result width')
        self.params=len(params);start=1+self.params
        need(rows[1:start]==[{'formal':v} for v in params],'signed formal order')
        nd=k.nat(h['variables'],96);ds=rows[start:start+nd];need(len(ds)==nd and all(set(r)=={'local'} for r in ds),'local declarations')
        self.types=[self.ty(t) for t in params+[r['local'] for r in ds]]
        self.ast,c=k.tree(rows[start+nd:-1]);need(rows[-1]=={'complete':c},'statement count')
        self.t=len(self.types);self.trace=trace
    def ty(self,t):
        if t in ('nonnull','raw_pointer'):return 'opaque'
        need(t in ('i8','i16','u8','u16','u32','bool','unit','uword'),'not signed scalar type');return t
    def operand(self,o):
        if set(o)=={'const'} and o['const']['type'] in ('i8','i16'):
            c=k.fields(o['const'],'type','bits');t=c['type'];_,_,b=bounds(t);return K(signed_bits(c['bits'],b)),t
        return super().operand(o)
    def rv(self,v):
        q=v['op']
        if q in ('cast','truncating_cast') and v.get('from') in ('i8','i16'):
            k.fields(v,'op','from','to','value');f=v['from'];t=v['to'];a=self.want(v['value'],f)
            need(t in ('i8','i16'),'signedness-changing cast not admitted')
            if f=='i8' and t=='i16':return a,t
            need(f=='i16' and t=='i8' and q=='cast','only exact narrow here');return checked(a,self.t,t),t
        if v.get('type') in ('i8','i16') and q in ('add_strict','sub_strict','mul_strict','lt','le','gt','ge','eq','ne'):
            k.fields(v,'op','type','lhs','rhs');t=v['type'];a=self.want(v['lhs'],t)+self.want(v['rhs'],t)
            if q in ('add_strict','sub_strict','mul_strict'):
                # Two sign-extended i16 operands cannot overflow i32, so
                # compare mathematical result to signed source width before storing.
                return checked(a+bytes([{'add_strict':0x6a,'sub_strict':0x6b,'mul_strict':0x6c}[q]]),self.t,t),t
            return a+bytes([{'lt':0x48,'le':0x4c,'gt':0x4a,'ge':0x4e,'eq':0x46,'ne':0x47}[q]]),'bool'
        need(q not in ('construct','extract','variant_of','variant_at','address_of','load'),'aggregate/pointer not admitted')
        return super().rv(v)
    def seq(self,items,labels=()):
        c=b''
        for item in items:
            x=item[0];q=x['op']
            if q=='return':
                k.fields(x,'op','value');c+=self.want(x['value'],self.signature[1])+b'\x0f'
            elif q=='direct_call':
                k.fields(x,'op','dst','args','callee','generic_args')
                need(not self.is_helper and x['callee']==self.helper and x['generic_args']==[] and len(x['args'])==2,'unsupported signed call edge')
                dst=k.nat(x['dst'],self.t-1);need(self.types[dst]=='i16','signed return width')
                a=self.want(x['args'][0],'i8');b=self.want(x['args'][1],'i16')
                if not self.trace:c+=a+b+op(0x10,0)+put(dst);continue
                c+=a+op(0x22,self.t)+b+op(0x22,self.t+1)+op(0x10,0)+put(dst)
                c+=G+K(8192)+b'\x4f'+IF+TRAP+END
                addr=G+K(3)+b'\x74'
                c+=addr+get(self.t)+K(255)+b'\x71'+get(self.t+1)+K(65535)+b'\x71'+K(8)+b'\x74\x72\x36\x02\x00'
                c+=addr+get(dst)+b'\x36\x02\x04'+G+K(1)+b'\x6a'+GS
            else:c+=super().seq([item],labels)
        return c
    def function(self):
        c=(K(0)+GS if self.trace and not self.is_helper else b'')+self.seq(self.ast)+TRAP
        return w.body(self.t-self.params+2,c)
def link(hd,md,hpin,mpin,trace):
    h=Signed(hd,hpin,hpin,False);m=Signed(md,mpin,hpin,trace)
    types=[b'\x60\x02\x7f\x7f\x01\x7f',b'\x60\x00\x01\x7f'];ft=[u(0),u(1),u(0)]
    guard=range_guard(0,'i8')+range_guard(1,'i16')+b'\x72'+IF+TRAP+END+get(0)+get(1)+op(0x10,0)
    funcs=[h.function(),m.function(),w.body(0,guard)];exp=[w.export('mix',2),w.export('main',1)];other={}
    if trace:
        types.append(b'\x60\x01\x7f\x01\x7f');ft.extend([u(1),u(2),u(2)])
        exp.extend(w.export(n,i) for n,i in [('trace_len',3),('trace_args',4),('trace_result',5)])
        other={5:b'\x01\x01\x01\x01',6:b'\x01\x7f\x01'+K(0)+END}
        funcs.append(w.body(0,G))
        for off in [0,4]:
            q=get(0)+G+b'\x4f'+IF+TRAP+END+get(0)+K(3)+b'\x74\x28\x02'+u(off)
            funcs.append(w.body(0,q))
    def vec(a):return u(len(a))+b''.join(a)
    sec={1:vec(types),3:vec(ft),7:vec(exp),10:vec(funcs),**other}
    return b'\x00asm\x01\x00\x00\x00'+b''.join(bytes([j])+u(len(v))+v for j,v in sorted(sec.items()))
def main(dest):
    dest.mkdir(parents=True,exist_ok=False)
    p=json.loads(Path(__file__).with_name('pins.json').read_bytes());need(p['archive']==PIN,'wrong signed input pins')
    z=w.zip_read(R/'k46/evidence/native.zip',PIN);need(z.read('terminal.tsv')==b'complete\t0\n','incomplete input receipt')
    seen=set()
    for ln in z.read('SHA256SUMS').decode().splitlines():
        d,n=ln.split('  ',1);need(n not in seen and w.sha(z.read(n))==d,'invalid receipt file');seen.add(n)
    need(seen==set(z.namelist())-{'SHA256SUMS','terminal.tsv'},'unlisted evidence')
    def packet(tag,meta):
        for n,ext in [('source','.rt'),('mir','.mir'),('typed','.jsonl')]:
            b=z.read(tag+ext);need(w.sha(b)==meta[n],'wrong upstream input');(dest/(tag+ext)).write_bytes(b)
        need(z.read(tag+'.status')==b'0\n' and not z.read(tag+'.stderr') and not z.read(tag+'.debug.stderr'),'typed export failed')
        return [json.loads(r) for r in z.read(tag+'.jsonl').splitlines()]
    h=packet('helper',p['helper']);hp=p['helper']['header'];need(z.read('helper.rt')==(R/'k46/helper.rt').read_bytes(),'helper source')
    need(z.read('driver.rt')==(R/'k46/driver.rt').read_bytes(),'driver source')
    cases={}
    expected={'exact':'returned 42','swapped':'returned 4','wrong_high':'returned 5','narrow_pos':'faulted: LossyCast','narrow_neg':'faulted: LossyCast','overflow_pos':'faulted: Overflow','overflow_neg':'faulted: Overflow'}
    need(set(p['cases'])==set(expected) and p['native_fault_equivalence']=='FAIL' and p['source_witness_verified'] is True,'missing witness or fault-edge divergence')
    for tag,status in expected.items():
        meta=p['cases'][tag];m=packet(tag,meta);mp=meta['header'];cases[tag]=(m,mp)
        elf=z.read(tag+'.native.elf');need(w.sha(elf)==meta['native'] and elf[18:20]==b'\x3e\x00','wrong native binary')
        lines=z.read(tag+'.interp.status').decode().splitlines();need(lines[0]==status and lines[1:]==meta['official_stack'],'different official interpreter status/stack')
        if status.startswith('faulted'):need(meta['native_fault_equivalence']=='FAIL_NATIVE_RETURNED_WHILE_INTERPRETER_FAULTED','concealed native parity failure')
        native=int(z.read(tag+'.native.status'));need(native==meta['native_exit'],'wrong native observed status')
        # Keep each original native fault observation distinct from official
        # interpreter fault and target Wasm trap.
        for name,t in [('plain',False),('trace',True)]:(dest/f'{tag}-{name}.wasm').write_bytes(link(h,m,hp,mp,t))
        if platform.machine()=='x86_64':
            ep=dest/(tag+'.elf');ep.write_bytes(elf);ep.chmod(0o700)
            run=subprocess.run([str(ep.resolve())],capture_output=True,timeout=10);rc=run.returncode if run.returncode>=0 else 128-run.returncode
            need(rc==native,'fresh native differs from archive')
            if status.startswith('returned'):need(not run.stdout and not run.stderr,'unexpected native streams')
            (dest/(tag+'.native-run.json')).write_text(json.dumps({'exit':rc,'raw_returncode':run.returncode,'stdout_hex':run.stdout.hex(),'stderr_hex':run.stderr.hex(),'sha256':meta['native'],'official_interpreter':status})+'\n')
    # Independently reproduce all sixteen earlier original typed Wasm binaries.
    old45=w.zip_read(R/'k45/evidence/x86_64.zip','8e3d6511c9adee877475325279efbf1ccfbf61b513f106e29031f3ddb683f081')
    p45=w.zip_read(R/'k44/evidence/native.zip','516a2e5f5837041d76648ebe677fff86efc0e5a6d0b347cf97a0782a23c4c889')
    h45=[json.loads(i) for i in p45.read('helper.jsonl').splitlines()]
    archive_reg=json.loads(old45.read('prior-wasm-regression.json'))
    need(len(archive_reg)==10,'missing earlier regression receipt')
    reg={}
    for tag in ('exact','swapped','wrong_high'):
        m45=[json.loads(i) for i in p45.read(tag+'.jsonl').splitlines()]
        for name,t in [('plain',False),('trace',True)]:
            b=prev.link(h45,m45,h45[0],m45[0],t);fn=f'{tag}-{name}.wasm'
            need(b==old45.read(fn),'regression in closed unsigned scalar ABI');reg[fn]=w.sha(b)
    old41=w.zip_read(R/'k41/evidence/x86_64.zip','6f2a2c6a17cbe979b8dd0c97769f0915c4234788015efa0c1fa90e41f0da3732')
    p41=w.zip_read(R/'k40/evidence/original.zip','7dd872d633f3d732b30dc89528a3e8eb4644d4f93cac9f85beda7a25382448f5')
    old43=w.zip_read(R/'k43/evidence/x86_64.zip','c54672bd92cd3b7eaf695437785efa579cc5c7d9ba86118b97c81fd55c68cc00')
    p43=w.zip_read(R/'k42/evidence/native.zip','6b49ed7aeaeaa7e544ae25d7f24c4c085eea6980ae26f38ed851dd7b70171627')
    bc=[w.zip_read(R/f'k38/evidence/{a}.zip',d).read('dual.wasm') for a,d in w.HOST_ZIPS.items()];need(bc[0]==bc[1],'K38 mismatch');base=bc[0]
    older={}
    for old,pkt,names,label in [(old41,p41,['exact','wrong'],41),(old43,p43,['exact','wrong_loop','wrong_tail'],43)]:
        for tag in names:
            rows=[json.loads(i) for i in pkt.read(tag+'.jsonl').splitlines()]
            for mode,t in [('plain',False),('trace',True)]:
                b=k.Lower(rows,t).build(base) if label==41 else prev.n.Lower(rows,t,rows[0]).build(base)
                fn=f'{tag}-{mode}.wasm';need(b==old.read(fn),'older Wasm regression');older[f'{label}/{tag}-{mode}']=w.sha(b)
    need(older==archive_reg,'older ten module receipt digests changed')
    (dest/'prior-wasm-regression.json').write_text(json.dumps({'newly_reemitted_k45':reg,'newly_reemitted_k41_k43':older},sort_keys=True)+'\n')
    m,mp=cases['exact'];i=next(i for i,r in enumerate(m) if r.get('op')=='direct_call');call=m[i];mut={}
    for tag,change in [('wrong_order',{'args':call['args'][::-1]}),('foreign_symbol',{'callee':'1'}),('wrong_arity',{'args':call['args'][:1]}),('unsigned_argument',{'args':[{'const':{'type':'u8','bits':5}},call['args'][1]]}),('unknown_local',{'dst':999})]:
        bad=copy.deepcopy(m);bad[i].update(change)
        try:link(h,bad,hp,mp,True)
        except ValueError as e:mut[tag]={'row':i,'patch':change,'error':str(e)}
        else:raise ValueError('accepted malformed signed call '+tag)
    v=next(i for i,r in enumerate(h) if r.get('op')=='assign' and r['value']['op']=='cast' and r['value'].get('from')=='i16' and r['value'].get('to')=='i8')
    bad=copy.deepcopy(h);bad[v]['value']['to']='u8'
    try:link(bad,m,hp,mp,False)
    except ValueError as e:mut['signedness_change']={'row':v,'patch':{'to':'u8'},'error':str(e)}
    else:raise ValueError('accepted unsigned narrow substitution')
    (dest/'abi-negatives.json').write_text(json.dumps(mut,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
