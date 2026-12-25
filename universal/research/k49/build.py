"""K49: exact official typed three-function acyclic graph, private bounded graph tracing."""
from pathlib import Path
import importlib.util,json,sys,platform,subprocess,copy
R=Path(__file__).resolve().parents[1]
def imp(n,p):
 s=importlib.util.spec_from_file_location(n,p);m=importlib.util.module_from_spec(s);s.loader.exec_module(m);return m
old=imp('k47',R/'k47/build.py');k=old.k;w=k.w
need=k.need;K=k.K;op=k.op;get=k.get;put=k.put;u=w.u;IF=k.IF;END=k.END;TRAP=k.TRAP;G=k.G;GS=k.GS;E=op(0x23,1);ES=op(0x24,1)
PIN='4be63b7ad68b80e471ed0f98c7841281967f9b98e0b586e77db86eafa30e10c2'
NUM={'u8':(0,255,8),'u16':(0,65535,16),'i8':(-128,127,8),'i16':(-32768,32767,16)}
def guard(local,t,arithmetic=False):
 lo,hi,_=NUM[t]
 if arithmetic and lo==0:return get(local)+K(hi)+b'\x4b' # unsigned arithmetic exact width
 # Canonical signed/unsigned value checking; supported mathematical bounds
 # all small enough for signed i32 compare.
 return get(local)+K(lo)+b'\x48'+get(local)+K(hi)+b'\x4a\x72'
def checked(c,tmp,t,arithmetic=False):
 return c+put(tmp)+guard(tmp,t,arithmetic)+IF+TRAP+END+get(tmp)
class Graph(k.Lower):
 def __init__(self,rows,pin,name,fns,trace):
    self.info=fns[name];self.fns=fns;self.name=name;self.trace=trace
    h=rows[0];need(h==pin and h==self.info['header'] and h['target_authorized'] is False and h['terms']==0,'unbound graph source packet')
    params,result=self.info['signature'];self.signature=(params,result);need(h['result']==result,'result signature')
    self.params=len(params);start=self.params+1
    need(rows[1:start]==[{'formal':v} for v in params] and sum('formal' in r for r in rows)==len(params),'formal order')
    nd=k.nat(h['variables'],96);ds=rows[start:start+nd];need(len(ds)==nd and all(set(r)=={'local'} for r in ds),'local vector')
    self.types=[self.ty(t) for t in params+[r['local'] for r in ds]];self.t=len(self.types)
    self.ast,c=k.tree(rows[start+nd:-1]);need(rows[-1]=={'complete':c},'typed statement count')
    self.by_id={data['header']['item']:fn for fn,data in fns.items()}
    need(len(self.by_id)==3,'duplicate function identity')
 def ty(self,t):
    if t in ('nonnull','raw_pointer'):return 'opaque'
    need(isinstance(t,str) and (t in NUM or t in ('u32','uword','bool','unit')),'not a closed scalar type');return t
 def operand(self,o):
    if set(o)=={'const'} and o['const']['type'] in NUM:
        c=k.fields(o['const'],'type','bits');t=c['type'];lo,hi,b=NUM[t];v=k.nat(c['bits'],(1<<b)-1)
        return K(v-(1<<b) if lo<0 and v&(1<<(b-1)) else v),t
    return super().operand(o)
 def rv(self,v):
    q=v['op']
    if q in ('cast','truncating_cast'):
        k.fields(v,'op','from','to','value');f,t=v['from'],v['to']
        need(q=='cast' and f in NUM and t in NUM and f!=t,'unsupported exact scalar cast')
        a=self.want(v['value'],f)
        if NUM[f][0]>=NUM[t][0] and NUM[f][1]<=NUM[t][1]:return a,t
        return checked(a,self.t,t),t
    if q in ('add_strict','sub_strict','mul_strict','lt','le','gt','ge','eq','ne') and v.get('type') in NUM:
        k.fields(v,'op','type','lhs','rhs');t=v['type'];a=self.want(v['lhs'],t)+self.want(v['rhs'],t);signed=NUM[t][0]<0
        if q in ('add_strict','sub_strict','mul_strict'):
            return checked(a+bytes([{'add_strict':0x6a,'sub_strict':0x6b,'mul_strict':0x6c}[q]]),self.t,t,True),t
        cmp={'eq':0x46,'ne':0x47,'lt':0x48 if signed else 0x49,'le':0x4c if signed else 0x4d,'gt':0x4a if signed else 0x4b,'ge':0x4e if signed else 0x4f}
        return a+bytes([cmp[q]]),'bool'
    need(q not in ('construct','extract','variant_of','variant_at','address_of','load'),'aggregate/foreign memory excluded')
    return super().rv(v)
 def seq(self,items,labels=()):
    c=b''
    for item in items:
        r=item[0];q=r['op']
        if q=='return':
            k.fields(r,'op','value');c+=self.want(r['value'],self.signature[1])+b'\x0f'
        elif q=='direct_call':
            k.fields(r,'op','callee','dst','args','generic_args')
            target=self.by_id.get(r['callee']);need(target in self.info['edges'] and r['generic_args']==[],'call graph edge not admitted')
            callee=self.fns[target];params,result=callee['signature'];need(len(r['args'])==len(params)==2,'wrong call arity')
            dst=k.nat(r['dst'],self.t-1);need(self.types[dst]==result,'call result type')
            a=self.want(r['args'][0],params[0]);b=self.want(r['args'][1],params[1]);j=callee['index']
            if not self.trace:c+=a+b+op(0x10,j)+put(dst);continue
            c+=a+op(0x22,self.t)+b+op(0x22,self.t+1)+op(0x10,j)+put(dst)
            # Successful edges logged in actual *completion* order. Nested leaf
            # returns before the bridge, and faulting calls never fabricate tuples.
            c+=E+IF+G+K(10000)+b'\x4f'+IF+TRAP+END
            addr=G+K(12)+b'\x6c'
            c+=addr+K(j)+b'\x36\x02\x00'
            c+=addr+get(self.t)+K(255)+b'\x71'+get(self.t+1)+K(65535)+b'\x71'+K(8)+b'\x74\x72\x36\x02\x04'
            c+=addr+get(dst)+b'\x36\x02\x08'+G+K(1)+b'\x6a'+GS+END
        else:c+=super().seq([item],labels)
    return c
 def function(self):return w.body(self.t-self.params+2,self.seq(self.ast)+TRAP)
def link(leaf,bridge,driver,p,tag,trace):
 fns={'leaf':{'header':p['leaf']['header'],'signature':(['u8','u16'],'u16'),'edges':[],'index':0},'bridge':{'header':p['bridge']['header'],'signature':(['i8','u16'],'i16'),'edges':['leaf'],'index':1},'driver':{'header':p['cases'][tag]['header'],'signature':([],'u8'),'edges':['leaf','bridge'],'index':2}}
 # Only two known upstream callees, bridge-to-leaf and driver-to-either; no cycles.
 funcs=[Graph(rows,fns[n]['header'],n,fns,trace).function() for n,rows in [('leaf',leaf),('bridge',bridge),('driver',driver)]]
 types=[b'\x60\x02\x7f\x7f\x01\x7f',b'\x60\x00\x01\x7f'];ft=[u(0),u(0),u(1),u(0),u(0),u(1)]
 exp=[w.export('mix',3),w.export('adjust',4),w.export('main',5)]
 for j,n in enumerate(['leaf','bridge']):
    a,b=fns[n]['signature'][0];guarded=(K(0)+ES if trace else b'')+guard(0,a)+guard(1,b)+b'\x72'+IF+TRAP+END+get(0)+get(1)+op(0x10,j)
    funcs.append(w.body(0,guarded))
 if trace:funcs.append(w.body(1,K(0)+GS+K(1)+ES+op(0x10,2)+put(0)+K(0)+ES+get(0)))
 else:funcs.append(w.body(0,op(0x10,2)))
 other={}
 if trace:
    types.append(b'\x60\x01\x7f\x01\x7f');ft.extend([u(1),u(2),u(2),u(2)])
    exp.extend(w.export(n,i) for n,i in [('trace_len',6),('trace_target',7),('trace_args',8),('trace_result',9)])
    other={5:b'\x01\x01\x02\x02',6:b'\x02\x7f\x01'+K(0)+END+b'\x7f\x01'+K(0)+END}
    funcs.append(w.body(0,G))
    for off in (0,4,8):funcs.append(w.body(0,get(0)+G+b'\x4f'+IF+TRAP+END+get(0)+K(12)+b'\x6c\x28\x02'+u(off)))
 def vec(a):return u(len(a))+b''.join(a)
 sec={1:vec(types),3:vec(ft),7:vec(exp),10:vec(funcs),**other}
 return b'\x00asm\x01\x00\x00\x00'+b''.join(bytes([j])+u(len(v))+v for j,v in sorted(sec.items()))
def prev_regression(dest):
 # Re-emit 30 original ordinary/instrumented binaries from genuine older
 # typed receipts independently; ensure all previously archived bytes stay.
 old41=w.zip_read(R/'k41/evidence/x86_64.zip','6f2a2c6a17cbe979b8dd0c97769f0915c4234788015efa0c1fa90e41f0da3732')
 p41=w.zip_read(R/'k40/evidence/original.zip','7dd872d633f3d732b30dc89528a3e8eb4644d4f93cac9f85beda7a25382448f5')
 old43=w.zip_read(R/'k43/evidence/x86_64.zip','c54672bd92cd3b7eaf695437785efa579cc5c7d9ba86118b97c81fd55c68cc00')
 p43=w.zip_read(R/'k42/evidence/native.zip','6b49ed7aeaeaa7e544ae25d7f24c4c085eea6980ae26f38ed851dd7b70171627')
 old45=w.zip_read(R/'k45/evidence/x86_64.zip','8e3d6511c9adee877475325279efbf1ccfbf61b513f106e29031f3ddb683f081')
 p45=w.zip_read(R/'k44/evidence/native.zip','516a2e5f5837041d76648ebe677fff86efc0e5a6d0b347cf97a0782a23c4c889')
 old47=w.zip_read(R/'k47/evidence/x86_64.zip','8382505c2809110170caad2991d9a95d8be1085ad8edc72beeec074dc4a687b5')
 p47=w.zip_read(R/'k46/evidence/native.zip','5922dd4d213d7d6b0d7d1f967145d78a9542dbb5848b7b276153517fa7298179')
 hosts=[w.zip_read(R/f'k38/evidence/{a}.zip',d).read('dual.wasm') for a,d in w.HOST_ZIPS.items()];need(hosts[0]==hosts[1],'K38 mismatch');base=hosts[0]
 reg={}
 for archive,pkt,names,label in [(old41,p41,['exact','wrong'],41),(old43,p43,['exact','wrong_loop','wrong_tail'],43),(old45,p45,['exact','swapped','wrong_high'],45),(old47,p47,['exact','swapped','wrong_high','narrow_pos','narrow_neg','overflow_pos','overflow_neg'],47)]:
    for tag in names:
        r=[json.loads(i) for i in pkt.read(tag+'.jsonl').splitlines()]
        for mode,t in [('plain',False),('trace',True)]:
            if label==41:b=k.Lower(r,t).build(base)
            elif label==43:b=old.prev.n.Lower(r,t,r[0]).build(base)
            else:
                h=[json.loads(i) for i in pkt.read('helper.jsonl').splitlines()]
                b=(old.prev.link if label==45 else old.link)(h,r,h[0],r[0],t)
            name=f'{tag}-{mode}.wasm';need(b==archive.read(name),'prior immutable Wasm bytes changed');reg[f'{label}/{name}']=w.sha(b)
 need(len(reg)==30,'incomplete older target regression')
 (dest/'prior-wasm-regression.json').write_text(json.dumps(reg,sort_keys=True)+'\n')
def main(dest):
 dest.mkdir(parents=True,exist_ok=False)
 p=json.loads(Path(__file__).with_name('pins.json').read_bytes());need(p['archive']==PIN and p['source_witness_verified'] is True,'bad graph source gate')
 z=w.zip_read(R/'k48/evidence/native.zip',PIN);need(z.read('terminal.tsv')==b'complete\t0\n','incomplete source witness')
 seen=set()
 for l in z.read('SHA256SUMS').decode().splitlines():
    h,f=l.split('  ',1);need(f not in seen and w.sha(z.read(f))==h,'wrong native manifest');seen.add(f)
 need(seen==set(z.namelist())-{'SHA256SUMS','terminal.tsv'},'unlisted source bytes')
 def packet(tag,meta):
    for n,ext in [('source','.rt'),('mir','.mir'),('typed','.jsonl')]:
        b=z.read(tag+ext);need(w.sha(b)==meta[n],'unbound upstream source or MIR');(dest/(tag+ext)).write_bytes(b)
    need(z.read(tag+'.status')==b'0\n' and not z.read(tag+'.stderr') and not z.read(tag+'.debug.stderr'),'official typed exporter failure')
    return [json.loads(i) for i in z.read(tag+'.jsonl').splitlines()]
 leaf,bridge=packet('leaf',p['leaf']),packet('bridge',p['bridge'])
 for tag in ('leaf','bridge','driver'):need(z.read(tag+'.rt')==(R/f'k48/{tag}.rt').read_bytes(),'source pin')
 need(p['leaf']['typed']=='aa7013cb16ff95f9f6326a0716d2d803460d7f24c7f32934bd4209a2d21b48cf','leaf not previously admitted')
 cases={}
 for tag,want in [('exact','returned 51'),('wrong_route','returned 4'),('wrong_tail','returned 5'),('cast_fault','faulted: LossyCast'),('leaf_overflow','faulted: Overflow'),('bridge_overflow','faulted: Overflow')]:
    meta=p['cases'][tag];rows=packet(tag,meta);cases[tag]=rows
    status=z.read(tag+'.interp.status').decode().splitlines();need(status[0]==want and status[1:]==meta['official_stack'],'official stack mismatch')
    elf=z.read(tag+'.native.elf');need(w.sha(elf)==meta['native'] and elf[18:20]==b'\x3e\x00','unbound native ELF')
    rc=int(z.read(tag+'.native.status'));need(rc==meta['native_exit'],'unbound native status')
    if want.startswith('faulted'):need(meta['native_fault_equivalence']!='not_applicable','fault parity hidden')
    for mode,t in [('plain',False),('trace',True)]:(dest/f'{tag}-{mode}.wasm').write_bytes(link(leaf,bridge,rows,p,tag,t))
    if platform.machine()=='x86_64':
        ep=dest/(tag+'.elf');ep.write_bytes(elf);ep.chmod(0o700);r=subprocess.run([str(ep.resolve())],capture_output=True,timeout=10)
        actual=r.returncode if r.returncode>=0 else 128-r.returncode;need(actual==rc,'fresh native status differs')
        if want.startswith('returned'):need(not r.stdout and not r.stderr,'unexpected positive native stream')
        (dest/(tag+'.native-run.json')).write_text(json.dumps({'exit':actual,'raw_returncode':r.returncode,'sha256':meta['native'],'stdout_hex':r.stdout.hex(),'stderr_hex':r.stderr.hex(),'official_interpreter':want,'native_fault_equivalence':meta['native_fault_equivalence']})+'\n')
 prev_regression(dest)
 m=cases['exact'];di=next(i for i,x in enumerate(m) if x.get('op')=='direct_call');bi=next(i for i,x in enumerate(bridge) if x.get('op')=='direct_call')
 neg={}
 for name,is_bridge,idx,patch in [('wrong_driver_callee',False,di,{'callee':p['leaf']['header']['item']}),('wrong_driver_argument_order',False,di,{'args':m[di]['args'][::-1]}),('unknown_callee',False,di,{'callee':'1'}),('bridge_self_cycle',True,bi,{'callee':p['bridge']['header']['item']}),('bridge_backedge_to_main',True,bi,{'callee':p['cases']['exact']['header']['item']}),('bridge_wrong_arity',True,bi,{'args':bridge[bi]['args'][:1]}),('bridge_generic_unadmitted',True,bi,{'generic_args':[0]}),('bridge_wrong_result_dst',True,bi,{'dst':999})]:
    bb,dd=copy.deepcopy(bridge),copy.deepcopy(m);(bb if is_bridge else dd)[idx].update(patch)
    try:link(leaf,bb,dd,p,'exact',True)
    except ValueError as e:neg[name]={'row':idx,'in_bridge':is_bridge,'patch':patch,'error':str(e)}
    else:raise ValueError('accepted malformed graph control '+name)
 (dest/'graph-negatives.json').write_text(json.dumps(neg,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
