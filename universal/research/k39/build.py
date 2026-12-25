"""K39: compile a closed Rattle driver from source and link it to the actual K38 module.

No new target ABI is assumed. This source subset deliberately does not claim a
general MIR parser or arbitrary structured-control lowering. Original wrapper
MIR and native ELFs are preserved as provenance, not used to guess a result.
"""
import hashlib, io, json, platform, re, struct, subprocess, sys, zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = '7447cd30072b14755b3e4b9c1a2658a14c41bc639b88764309842b0ce837f32b'
WASM = 'fbd37a9601e90621a5211705139e6b0a6b540bfad29d08d030005d6c99c16425'
HOST_ZIPS = {
    'x86_64': '79c95ccbe01e02f5b70df56bea19f7ddd4526cf657ed3d83b15a5f16aaea287f',
    'aarch64': '67711bc564f91618ad640e56e94f1fe60c6d65556902968e92cff93814b315e0',
}
ORACLES = {
    'exact': (27,'d21d85ec2467a4c586d1d3fba0ed7c5c4dfa00155c4afad94e8332deb3a692cc','83cb8a0e9cb8d2306db9ab3560830faddd02862a5078d54c8ca905cdd926424a','21dc859978be9b28c96f751beaf6ab60b8818dfdc451537a3fab44dbc0ba4817'),
    'wrong': (2,'3ad6c8aaaf57baca7a96c7d388d3bd427e929556b7c746cb4227b76137a10b08','c09f7b81d569a2f259f20453818aed7ba0188e4cb7482a2a73808fb4bbf3f90c','bf24625d2a976d8d8933763200d47c1ae1f6c0b6e7faeef95be5f329e28396de'),
}
def need(v,m):
    if not v: raise ValueError(m)
def sha(v): return hashlib.sha256(v).hexdigest()
def zip_read(p,h):
    b=p.read_bytes(); need(sha(b)==h, 'pinned ZIP '+str(p))
    z=zipfile.ZipFile(io.BytesIO(b)); need(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()),'ZIP integrity'); return z

# Parser for exactly this declaration, Option match, loop, cast and final
# expression. No unconsumed tokens; every numeric operand is parsed and typed.
class Parse:
    def __init__(self,src):
        src=re.sub(r'//[^\n]*','',src.decode('ascii'))
        self.t=re.findall(r'\s+|::|=>|->|\+=|==|\d+u16|\d+|[A-Za-z_][A-Za-z0-9_]*|.',src)
        self.t=[t for t in self.t if not t.isspace()];self.i=0
    def seq(self,s):
        a=s.split();need(self.t[self.i:self.i+len(a)]==a,'expected '+s);self.i+=len(a)
    def num(self,bits):
        need(self.i<len(self.t),'missing number');t=self.t[self.i];self.i+=1
        r=re.fullmatch(r'(\d+)u16' if bits==16 else r'(\d+)',t)
        need(r and int(r[1])<(1<<bits),'out-of-range or ill-typed literal');return int(r[1])
    def match(self,arg):
        self.seq('match variants :: lent ( '+arg+' ) { Some (');expected=self.num(8)
        self.seq(') => { } , _ => return');fail=self.num(8);self.seq(', }')
        return {'want':expected,'fail':fail}
    def parse(self):
        self.seq('fn main ( ) -> u8 {')
        first=self.match('None');self.seq('let mut i =');start=self.num(16)
        self.seq('; while i <');stop=self.num(16);self.seq('{')
        repeat=self.match('Some ( i as u8 )');self.seq('i +=');step=self.num(16)
        self.seq('; } if i ==');cmp=self.num(16);self.seq('{');yes=self.num(8)
        self.seq('} else {');no=self.num(8);self.seq('} }');need(self.i==len(self.t),'trailing tokens')
        # Prove finite progress and trace buffer bounds before code generation.
        need(step>0,'non-progress loop')
        loops=max(0,(stop-start+step-1)//step)
        need(start+loops*step<65536 and loops<=256,'unsupported wraparound or trace bound')
        return dict(first=first,start=start,stop=stop,step=step,repeat=repeat,cmp=cmp,yes=yes,no=no)

def u(n):
    need(n>=0,'negative uleb');b=[]
    while n>=128:b.append((n&127)|128);n>>=7
    return bytes(b+[n])
def s(n):
    b=[]
    while True:
        x=n&127;n>>=7;done=(n==0 and not x&64) or (n==-1 and x&64)
        b.append(x if done else x|128)
        if done:return bytes(b)
def read_u(data,pos):
    n=0
    for shift in range(0,35,7):
        need(pos<len(data),'short uleb');v=data[pos];pos+=1;n|=(v&127)<<shift
        if v<128:return n,pos
    raise ValueError('long uleb')
def addvec(data,extra):
    n,p=read_u(data,0);return u(n+len(extra))+data[p:]+b''.join(extra)
def op(code,*indices):return bytes([code])+b''.join(u(x) for x in indices)
def K(i):return b'\x41'+s(i)
def body(locals_,code):
    raw=(b'\x01'+u(locals_)+b'\x7f' if locals_ else b'\x00')+code+b'\x0b'
    return u(len(raw))+raw
def export(name,idx):
    b=name.encode('ascii');return u(len(b))+b+b'\x00'+u(idx)

def link(src,base,trace):
    need(sha(base)==WASM,'wrong K38 module')
    ast=Parse(src).parse()
    need(base[:8]==b'\x00asm\x01\x00\x00\x00','not Wasm v1')
    sec={};custom=[];i=8
    while i<len(base):
        name=base[i];n,p=read_u(base,i+1);chunk=base[p:p+n];i=p+n;need(len(chunk)==n,'section overrun')
        if name==0:custom.append(chunk)
        else:
            need(name not in sec,'duplicate section');sec[name]=chunk
    need(set(sec)=={1,3,5,7,10},'unexpected sealed K38 module')
    nt=read_u(sec[1],0)[0];nf=read_u(sec[3],0)[0]
    ne,pos=read_u(sec[7],0);n,pos=read_u(sec[7],pos)
    need(ne==1 and sec[7][pos:pos+n]==b'lent' and sec[7][pos+n]==0,'K38 ABI')
    li,last=read_u(sec[7],pos+n+1);need(last==len(sec[7]) and li<nf,'K38 function index')
    sec[1]=addvec(sec[1],[b'\x60\x00\x01\x7f',b'\x60\x01\x7f\x01\x7f'] if trace else [b'\x60\x00\x01\x7f'])
    sec[3]=addvec(sec[3],[u(nt),u(nt),u(nt+1)] if trace else [u(nt)])
    sec[7]=addvec(sec[7],[export('main',nf),export('trace_len',nf+1),export('trace_at',nf+2)] if trace else [export('main',nf)])
    if trace:sec[6]=b'\x01\x7f\x01'+K(0)+b'\x0b'
    get=lambda n:op(0x20,n);put=lambda n:op(0x21,n)
    g=op(0x23,0);gs=op(0x24,0)
    def check(arg,m):
        if trace:
            # Record the actual input + result in private memory, disjoint
            # from address 64 used by the pinned two-byte Option cell.
            run=arg+op(0x22,1)+op(0x10,li)+put(2)
            addr=K(4096)+g+K(2)+b'\x74\x6a'
            run+=addr+get(1)+get(2)+K(16)+b'\x74\x72\x36\x02\x00'
            run+=g+K(1)+b'\x6a'+gs+get(2)
        else:run=arg+op(0x10,li)
        return run+K(m['want']+1)+b'\x47\x04\x40'+K(m['fail'])+b'\x0f\x0b'
    code=(K(0)+gs if trace else b'')+check(K(0),ast['first'])+K(ast['start'])+put(0)
    code+=b'\x02\x40\x03\x40'+get(0)+K(ast['stop'])+b'\x49\x45'+op(0x0d,1)
    code+=check(get(0)+K(255)+b'\x71'+K(1)+b'\x6a',ast['repeat'])
    code+=get(0)+K(ast['step'])+b'\x6a'+put(0)+op(0x0c,0)+b'\x0b\x0b'
    code+=get(0)+K(ast['cmp'])+b'\x46\x04\x7f'+K(ast['yes'])+b'\x05'+K(ast['no'])+b'\x0b'
    functions=[body(3 if trace else 1,code)]
    if trace:
        at=get(0)+g+b'\x4f\x04\x40\x00\x0b'+K(4096)+get(0)+K(2)+b'\x74\x6a\x28\x02\x00'
        functions+=[body(0,g),body(0,at)]
    sec[10]=addvec(sec[10],functions)
    binary=base[:8]+b''.join(bytes([k])+u(len(v))+v for k,v in sorted(sec.items()))
    binary+=b''.join(b'\x00'+u(len(v))+v for v in custom)
    return binary,ast

def main(dest):
    dest.mkdir(parents=True,exist_ok=False)
    z=zip_read(ROOT/'k37/evidence/native.zip',ARCHIVE)
    bases=[zip_read(ROOT/f'k38/evidence/{h}.zip',sig).read('dual.wasm') for h,sig in HOST_ZIPS.items()]
    need(bases[0]==bases[1] and sha(bases[0])==WASM,'cross-host K38 binary')
    base=bases[0];(dest/'k38-lent.wasm').write_bytes(base)
    for label,(rc,hs,hm,he) in ORACLES.items():
        src=z.read(label+'.rt');mir=z.read(label+'-wrapper.mir');elf=z.read(label+'.native.elf')
        need(tuple(map(sha,[src,mir,elf]))==(hs,hm,he),'wrong K37 artifacts')
        need(z.read(label+'.native.status')==f'{rc}\n'.encode() and z.read(label+'.interp.status')==f'returned {rc}\n'.encode(),'mismatched independent source oracles')
        (dest/(label+'.rt')).write_bytes(src);(dest/(label+'.mir')).write_bytes(mir)
        for name,trace in (('plain',False),('trace',True)):
            wasm,ast=link(src,base,trace);(dest/f'{label}-{name}.wasm').write_bytes(wasm)
        (dest/(label+'.ast.json')).write_text(json.dumps(ast,sort_keys=True)+'\n')
        if platform.machine()=='x86_64':
            p=dest/(label+'.elf');p.write_bytes(elf);p.chmod(0o700)
            r=subprocess.run([str(p.resolve())],capture_output=True,timeout=15)
            need((r.returncode,r.stdout,r.stderr)==(rc,b'',b''),'fresh native x86-64 run differs')
            (dest/(label+'.native-run.json')).write_text(json.dumps({'sha256':he,'exit':r.returncode,'stdout_hex':r.stdout.hex(),'stderr_hex':r.stderr.hex()})+'\n')
    src=z.read('exact.rt')
    controls={}
    for name,old,new in [('unknown_call',b'variants::lent(None)',b'foreign::lent(None)'),('no_progress',b'i += 1u16',b'i += 0u16'),('bad_u8',b'Some(1)',b'Some(256)'),('too_many',b'while i < 256u16',b'while i < 257u16'),('trailing_junk',b'\n}',b'\n} invalid')]:
        mutant=src.replace(old,new,1);need(mutant!=src,'empty mutation')
        try:link(mutant,base,False)
        except ValueError as e:controls[name]=str(e)
        else:raise ValueError('accepted '+name)
    # Exercise the untaken source arms with legal variants. These are local
    # compiler diagnostics, not additional archived native source proofs.
    for name,old,new in [('no_iter',b'while i < 256u16',b'while i < 0u16'),('first_miss',b'Some(1)',b'Some(0)'),('stride',b'i += 1u16',b'i += 2u16')]:
        mutant=src.replace(old,new,1);w,_=link(mutant,base,True);(dest/(name+'.wasm')).write_bytes(w)
    (dest/'admission.json').write_text(json.dumps(controls,sort_keys=True)+'\n')
    print('verified actual driver sources/MIR, native and interpreter receipts; five bounded syntax/domain refusals')
if __name__=='__main__': main(Path(sys.argv[1]))

