"""K45: closed scalar two-argument helper ABI from pinned actual K44 typed MIR."""
from pathlib import Path
import importlib.util,copy,json,sys,platform,subprocess
R=Path(__file__).resolve().parents[1]
def imp(n,p):
    s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
k=imp('k41_old',R/'k41/build.py');n=imp('k43_old',R/'k43/build.py')
w=k.w;need=k.need;K=k.K;op=k.op;get=k.get;put=k.put;u=w.u;IF=k.IF;END=k.END;G=k.G;GS=k.GS;TRAP=k.TRAP
PIN='516a2e5f5837041d76648ebe677fff86efc0e5a6d0b347cf97a0782a23c4c889'
class Scalar(k.Lower):
    def __init__(self,rows,pin,helper_header,trace):
        h=rows[0];need(h==pin,'wrong scalar typed function header')
        need(h['kind']=='source-only' and h['target_authorized'] is False and h['terms']==0,'non-monomorphic scalar header')
        self.signature=(['u8','u16'],'u16') if h==helper_header else ([],'u8')
        params,result=self.signature;need(h['result']==result,'result signature')
        self.params=len(params);start=1+self.params
        need(rows[1:start]==[{'formal':t} for t in params],'ordered formal types')
        nd=h['variables'];k.nat(nd,96)
        decls=rows[start:start+nd];need(all(set(r)=={'local'} for r in decls),'local declaration field')
        self.locals=params+[r['local'] for r in decls];self.types=[self.ty(t) for t in self.locals]
        self.ast,c=k.tree(rows[start+nd:-1]);need(rows[-1]=={'complete':c},'statement count')
        self.t=len(self.types);self.trace=trace;self.helper=helper_header['item'];self.is_helper=h==helper_header
    def ty(self,t):
        if t in ('nonnull','raw_pointer'):return 'opaque' # declarations only
        need(t in ('u8','u16','u32','bool','unit','uword'),'not closed scalar type');return t
    def rv(self,v):
        q=v['op']
        if q=='mul_strict':
            k.fields(v,'op','type','lhs','rhs');t=self.ty(v['type']);need(t in ('u8','u16'),'strict multiplication width')
            a=self.want(v['lhs'],t)+self.want(v['rhs'],t)
            return a+b'\x6c'+op(0x22,self.t)+K(255 if t=='u8' else 65535)+b'\x4b'+IF+TRAP+END+get(self.t),t
        if q=='cast' and v.get('from')=='u8' and v.get('to')=='u16':
            k.fields(v,'op','from','to','value');return self.want(v['value'],'u8'),'u16'
        need(q not in ('construct','extract','variant_of','variant_at','address_of','load'),'not a scalar rvalue')
        return super().rv(v)
    def seq(self,items,labels=()):
        c=b''
        for item in items:
            x=item[0];q=x['op']
            if q=='return':
                k.fields(x,'op','value');c+=self.want(x['value'],self.signature[1])+b'\x0f'
            elif q=='direct_call':
                k.fields(x,'op','callee','dst','args','generic_args')
                need(not self.is_helper and x['callee']==self.helper and x['generic_args']==[] and len(x['args'])==2,'wrong closed call graph or arity')
                dst=k.nat(x['dst'],self.t-1);need(self.types[dst]=='u16','callee result width')
                a=self.want(x['args'][0],'u8');b=self.want(x['args'][1],'u16')
                if not self.trace:c+=a+b+op(0x10,0)+put(dst);continue
                # Capture actual evaluated arguments and helper result. Two
                # private i32 words per call; 8,192 entries fit one page.
                c+=a+op(0x22,self.t)+b+op(0x22,self.t+1)+op(0x10,0)+put(dst)
                c+=G+K(8192)+b'\x4f'+IF+TRAP+END
                addr=G+K(3)+b'\x74'
                c+=addr+get(self.t)+get(self.t+1)+K(8)+b'\x74\x72\x36\x02\x00'
                c+=addr+get(dst)+b'\x36\x02\x04'+G+K(1)+b'\x6a'+GS
            else:c+=super().seq([item],labels)
        return c
    def function(self):
        c=(K(0)+GS if self.trace and not self.is_helper else b'')+self.seq(self.ast)+TRAP
        return w.body(len(self.types)-self.params+2,c)

def link(hd,md,hpin,mpin,trace):
    h=Scalar(hd,hpin,hpin,False);m=Scalar(md,mpin,hpin,trace)
    # No imports, native binary translation, prebuilt target module or source parser.
    types=[b'\x60\x02\x7f\x7f\x01\x7f',b'\x60\x00\x01\x7f']
    ft=[u(0),u(1),u(0)]
    # Boundary guard for external callers; comparisons unsigned before any arithmetic.
    guard=get(0)+K(255)+b'\x4b'+get(1)+K(65535)+b'\x4b\x72'+IF+TRAP+END+get(0)+get(1)+op(0x10,0)
    functions=[h.function(),m.function(),w.body(0,guard)];names=['mix','main'];exp=[w.export('mix',2),w.export('main',1)];other={}
    if trace:
        types.append(b'\x60\x01\x7f\x01\x7f');ft.extend([u(1),u(2),u(2)])
        exp.extend(w.export(n,i) for n,i in [('trace_len',3),('trace_args',4),('trace_result',5)])
        other={5:b'\x01\x01\x01\x01',6:b'\x01\x7f\x01'+K(0)+END}
        functions.append(w.body(0,G))
        for off in [0,4]:
            q=get(0)+G+b'\x4f'+IF+TRAP+END+get(0)+K(3)+b'\x74\x28\x02'+u(off)
            functions.append(w.body(0,q))
    def vec(a):return u(len(a))+b''.join(a)
    sec={1:vec(types),3:vec(ft),7:vec(exp),10:vec(functions),**other}
    return b'\x00asm\x01\x00\x00\x00'+b''.join(bytes([k])+u(len(v))+v for k,v in sorted(sec.items()))
def main(dest):
    dest.mkdir(parents=True,exist_ok=False)
    p=json.loads(Path(__file__).with_name('pins.json').read_bytes());need(p['archive']==PIN,'wrong official scalar receipt pins')
    z=w.zip_read(R/'k44/evidence/native.zip',PIN)
    need(z.read('terminal.tsv')==b'complete\t0\n','incomplete native/typed proof')
    seen=set()
    for line in z.read('SHA256SUMS').decode().splitlines():
        d,name=line.split('  ',1);need(name not in seen and w.sha(z.read(name))==d,'invalid native manifest');seen.add(name)
    need(seen==set(z.namelist())-{'terminal.tsv','SHA256SUMS'},'unlisted receipt members')
    def packet(label,meta):
        for field,sfx in [('source','.rt'),('mir','.mir'),('typed','.jsonl')]:
            data=z.read(label+sfx);need(w.sha(data)==meta[field],'unbound exact upstream packet');(dest/(label+sfx)).write_bytes(data)
        need(z.read(label+'.status')==b'0\n' and not z.read(label+'.stderr') and not z.read(label+'.debug.stderr'),'typed export failed')
        return [json.loads(l) for l in z.read(label+'.jsonl').splitlines()]
    h=packet('helper',p['helper']);hp=p['helper']['header'];need(z.read('helper.rt')==(R/'k44/helper.rt').read_bytes(),'wrong helper source')
    need(z.read('driver.rt')==(R/'k44/driver.rt').read_bytes(),'wrong wrapper source')
    cases={}
    for label,rc in [('exact',33),('swapped',4),('wrong_high',5)]:
        meta=p['cases'][label];m=packet(label,meta);mp=meta['header'];cases[label]=(m,mp)
        elf=z.read(label+'.native.elf');need(w.sha(elf)==meta['native'] and elf[18:20]==b'\x3e\x00','wrong native executable')
        need(z.read(label+'.native.status')==f'{rc}\n'.encode() and z.read(label+'.interp.status')==f'returned {rc}\n'.encode(),'upstream statuses disagree')
        need(not any(z.read(label+'.'+f) for f in ('native.err','native.out','interp.err','interp.out')),'nonempty oracle streams')
        for name,t in [('plain',False),('trace',True)]:(dest/f'{label}-{name}.wasm').write_bytes(link(h,m,hp,mp,t))
        if platform.machine()=='x86_64':
            ep=dest/(label+'.elf');ep.write_bytes(elf);ep.chmod(0o700);r=subprocess.run([str(ep.resolve())],capture_output=True,timeout=10)
            need((r.returncode,r.stdout,r.stderr)==(rc,b'',b''),'fresh native run disagreement')
            (dest/(label+'.native-run.json')).write_text(json.dumps({'exit':r.returncode,'sha256':meta['native'],'stdout_hex':r.stdout.hex(),'stderr_hex':r.stderr.hex()})+'\n')
    # Re-emit every original K41 and K43 ordinary/instrumented module, independent
    # of the new scalar ABI. All ten target binaries must reproduce exactly.
    hosts=[w.zip_read(R/f'k38/evidence/{a}.zip',d).read('dual.wasm') for a,d in w.HOST_ZIPS.items()];need(hosts[0]==hosts[1],'K38 mismatch');base=hosts[0]
    old41=w.zip_read(R/'k41/evidence/x86_64.zip','6f2a2c6a17cbe979b8dd0c97769f0915c4234788015efa0c1fa90e41f0da3732')
    p41=w.zip_read(R/'k40/evidence/original.zip','7dd872d633f3d732b30dc89528a3e8eb4644d4f93cac9f85beda7a25382448f5')
    old43=w.zip_read(R/'k43/evidence/x86_64.zip','c54672bd92cd3b7eaf695437785efa579cc5c7d9ba86118b97c81fd55c68cc00')
    p43=w.zip_read(R/'k42/evidence/native.zip','6b49ed7aeaeaa7e544ae25d7f24c4c085eea6980ae26f38ed851dd7b70171627')
    receipts={}
    for archive,typed,names,lower in [(old41,p41,['exact','wrong'],41),(old43,p43,['exact','wrong_loop','wrong_tail'],43)]:
        for tag in names:
            rows=[json.loads(i) for i in typed.read(tag+'.jsonl').splitlines()]
            for mode,trace in [('plain',False),('trace',True)]:
                b=k.Lower(rows,trace).build(base) if lower==41 else n.Lower(rows,trace,rows[0]).build(base)
                need(b==archive.read(f'{tag}-{mode}.wasm'),'regression in existing typed target');receipts[f'{lower}/{tag}-{mode}']=w.sha(b)
    (dest/'prior-wasm-regression.json').write_text(json.dumps(receipts,sort_keys=True)+'\n')
    m,mp=cases['exact'];idx=next(i for i,r in enumerate(m) if r.get('op')=='direct_call');call=m[idx];mut={}
    for tag,edit in [('wrong_parameter_order',{'args':list(reversed(call['args']))}),('wrong_arity',{'args':call['args'][:1]}),('unknown_item',{'callee':'1'}),('generic_unadmitted',{'generic_args':[0]}),('out_of_range_local',{'dst':10000})]:
        x=copy.deepcopy(m);x[idx].update(edit)
        try:link(h,x,hp,mp,False)
        except ValueError as e:mut[tag]={'row':idx,'patch':edit,'error':str(e)}
        else:raise ValueError('accepted malformed ABI '+tag)
    x=copy.deepcopy(h);x[1],x[2]=x[2],x[1]
    try:link(x,m,hp,mp,False)
    except ValueError as e:mut['wrong_formals']={'swapped_rows':[1,2],'error':str(e)}
    else:raise ValueError('accepted swapped helper formal vector')
    (dest/'abi-negatives.json').write_text(json.dumps(mut,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
