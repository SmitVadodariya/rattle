"""K43: independently compiled nested-loop Rattle source, exact typed MIR only.

The SHA-pinned full native/typed archive is an input gate. No source-pattern
emitter is used and no target instructions are selected from oracle status.
"""
from pathlib import Path
import json,sys,platform,subprocess,copy,importlib.util,hashlib
R=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('k41',R/'k41/build.py');k=importlib.util.module_from_spec(s);s.loader.exec_module(k)
w=k.w;need=k.need
PINS=Path(__file__).with_name('pins.json')
PINNED_HASH='6b49ed7aeaeaa7e544ae25d7f24c4c085eea6980ae26f38ed851dd7b70171627'
class Lower(k.Lower):
    def __init__(self,rows,trace,header):
        # Deliberately keep K41's strict typed shape admission and only bind
        # the new immutable header after the original archive verification.
        need(header['item']==k.HEADER['item'] and header['kind']=='source-only' and header['result']=='u8' and header['target_authorized'] is False,'unsupported function identity')
        old=k.HEADER
        try:
            k.HEADER=header
            super().__init__(rows,trace)
        finally:k.HEADER=old
    def rv(self,v):
        if v['op']!='mul_strict':return super().rv(v)
        k.fields(v,'op','type','lhs','rhs')
        t=self.ty(v['type']);need(t in ('u8','u16'),'strict multiplication width')
        # max u16 * max u16 fits in unsigned 32 bits; the unsigned compare
        # against the source width catches overflow before writing the destination.
        a=self.want(v['lhs'],t)+self.want(v['rhs'],t)
        return a+b'\x6c'+k.op(0x22,self.t)+k.K(255 if t=='u8' else 65535)+b'\x4b'+k.IF+k.TRAP+k.END+k.get(self.t),t

def read_pins():
    o=json.loads(PINS.read_text())
    need(o['archive']==PINNED_HASH and set(o['cases'])=={'exact','wrong_loop','wrong_tail'},'wrong pin set')
    return o
def main(dest):
    dest.mkdir(parents=True,exist_ok=False)
    p=read_pins();z=w.zip_read(R/'k42/evidence/native.zip',PINNED_HASH)
    need(z.read('terminal.tsv')==b'complete\t0\n','incomplete compiler run')
    listed=set()
    for line in z.read('SHA256SUMS').decode().splitlines():
        h,n=line.split('  ',1);need(n not in listed and w.sha(z.read(n))==h,'wrong native artifact manifest');listed.add(n)
    need(listed==set(z.namelist())-{'terminal.tsv','SHA256SUMS'},'unaccounted receipt file')
    need(w.sha(z.read('variants.mir'))=='1f61c580aea0ef950e5a54f957decb36c9c5d97922d5bb5f4d97b02495d254be','changed admitted callee')
    need(w.sha(z.read('variants.rt'))=='4656d2768f6c5ca38033e2bca36ba49f1b4cc44fefb1661833bb27b6d8214dbb','changed callee source')
    expected_src=(R/'k42/case.rt').read_bytes();need(z.read('case.rt')==expected_src,'changed new program source')
    hosts=[w.zip_read(R/f'k38/evidence/{h}.zip',d).read('dual.wasm') for h,d in w.HOST_ZIPS.items()]
    need(hosts[0]==hosts[1],'K38 binary differs across hosts');base=hosts[0];need(w.sha(base)==w.WASM,'K38 module identity')
    old=w.zip_read(R/'k41/evidence/x86_64.zip','6f2a2c6a17cbe979b8dd0c97769f0915c4234788015efa0c1fa90e41f0da3732')
    prior=w.zip_read(R/'k40/evidence/original.zip','7dd872d633f3d732b30dc89528a3e8eb4644d4f93cac9f85beda7a25382448f5')
    for label in ('exact','wrong'):
        rows=[json.loads(x) for x in prior.read(label+'.jsonl').splitlines()]
        for name,t in [('plain',False),('trace',True)]:
            b=Lower(rows,t,k.HEADER).build(base)
            need(b==old.read(f'{label}-{name}.wasm'),'old typed compiler regression')
    (dest/'k41-regression.json').write_text(json.dumps({'prior_modules_equal':4,'candidate':p['candidate']})+'\n')
    inputs={}
    for label,rc in [('exact',29),('wrong_loop',4),('wrong_tail',7)]:
        head=p['cases'][label]['header'];src=z.read(label+'.rt');mir=z.read(label+'-wrapper.mir');typed=z.read(label+'.jsonl');elf=z.read(label+'.native.elf')
        need(all(w.sha(b)==p['cases'][label][n] for n,b in [('source',src),('mir',mir),('typed',typed),('native',elf)]),'unbound source or MIR')
        need(z.read(label+'.status')==b'0\n' and z.read(label+'.native.status')==f'{rc}\n'.encode() and z.read(label+'.interp.status')==f'returned {rc}\n'.encode(),'upstream status mismatch')
        need(all(not z.read(label+'.'+n) for n in ('stderr','native.out','native.err','interp.out','interp.err','debug.stderr')),'nonempty diagnostic stream')
        rows=[json.loads(x) for x in typed.splitlines()];need(rows[0]==head,'header mismatch');inputs[label]=(rows,head)
        (dest/(label+'.rt')).write_bytes(src);(dest/(label+'.mir')).write_bytes(mir);(dest/(label+'.jsonl')).write_bytes(typed)
        for name,t in [('plain',False),('trace',True)]: (dest/f'{label}-{name}.wasm').write_bytes(Lower(rows,t,head).build(base))
        if platform.machine()=='x86_64':
            ep=dest/(label+'.elf');ep.write_bytes(elf);ep.chmod(0o700)
            run=subprocess.run([str(ep.resolve())],capture_output=True,timeout=10)
            need((run.returncode,run.stdout,run.stderr)==(rc,b'',b''),'native replay failed')
            (dest/(label+'.native-run.json')).write_text(json.dumps({'sha256':w.sha(elf),'exit':run.returncode,'stderr_hex':run.stderr.hex(),'stdout_hex':run.stdout.hex()})+'\n')
    rows,h=inputs['exact']
    def idx(pred):
        a=[i for i,r in enumerate(rows) if pred(r)];need(len(a)==1,'ambiguous diagnostic edit');return a[0]
    mi=idx(lambda r:r.get('op')=='assign' and r['value']['op']=='mul_strict')
    need(rows[mi]['value']['rhs']=={'const':{'type':'u16','bits':16}},'unexpected genuine multiplication right operand')
    call=next(i for i,r in enumerate(rows) if r.get('op')=='direct_call');ex=next(i for i,r in enumerate(rows) if r.get('op')=='exit')
    controls={};refused={}
    def mutate(name,i,patch,valid):
        xs=copy.deepcopy(rows);xs[i].update(patch);controls[name]={'row':i,'patch':patch}
        try:b=Lower(xs,True,h).build(base)
        except ValueError as e:
            if valid:raise
            refused[name]=str(e);return
        need(valid,'accepted '+name);(dest/(name+'.wasm')).write_bytes(b)
    c=lambda n,t='u16':{'const':{'type':t,'bits':n}}
    v=rows[mi]['value']
    mutate('zero_product',mi,{'value':dict(v,rhs=c(0))},True)
    mutate('multiply_overflow',mi,{'value':dict(v,lhs=c(65535),rhs=c(65535))},True)
    mutate('wrong_mul_width',mi,{'value':dict(v,type='u8')},False)
    mutate('wrong_mul_constant',mi,{'value':dict(v,rhs=c(65536))},False)
    mutate('unbound_callee',call,{'callee':'1'},False)
    mutate('invalid_exit',ex,{'depth':99},False)
    mutate('unsupported_arithmetic',mi,{'value':dict(v,op='div_wrap')},False)
    mutate('local_overrun',mi,{'dst':999},False)
    (dest/'mutations.json').write_text(json.dumps({'controls':controls,'rejected':refused},indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
