"""K51: exact bounded self-recursive typed MIR, independently checked rank guard."""
from pathlib import Path
import importlib.util,json,sys,platform,subprocess,copy
R=Path(__file__).resolve().parents[1]
s=importlib.util.spec_from_file_location('k49',R/'k49/build.py');old=importlib.util.module_from_spec(s);s.loader.exec_module(old)
k=old.k;w=k.w;need=k.need;K=k.K;op=k.op;get=k.get;put=k.put;u=w.u;IF=k.IF;END=k.END;TRAP=k.TRAP;G=k.G;GS=k.GS;E=old.E;ES=old.ES
PIN='7d4b2154b8933a50c607b5be162cf546f2e97753178c9262b1bfc843102a6fca'
def rank_fault(parent_n,child_n,parent_bias,child_bias):
 # All operands are admitted u8/u16 representations. Exact decrement and
 # unchanged bias, not merely a depth guess; parent zero cannot recurse.
 return child_n+K(1)+b'\x6a'+parent_n+b'\x47'+child_bias+parent_bias+b'\x47\x72'
def rank_proof(rows,p):
 h=rows[0];need(h==p['helper']['header'],'changed recursive identity')
 need(rows[1:3]==[{'formal':'u8'},{'formal':'u16'}],'recursive ABI')
 cs=[(i,r) for i,r in enumerate(rows) if r.get('op')=='direct_call'];need(len(cs)==1,'multiple recursion sites')
 i,c=cs[0];need(c['callee']==h['item'] and c['generic_args']==[] and len(c['args'])==2 and c['args'][1]=={'copy':1},'not direct self with unchanged bias')
 need(set(c['args'][0])=={'copy'},'rank not local')
 rank=c['args'][0]['copy'];defs=[(j,r) for j,r in enumerate(rows) if r.get('op')=='assign' and r['dst']==rank]
 expected={'op':'sub_strict','type':'u8','lhs':{'copy':0},'rhs':{'const':{'type':'u8','bits':1}}}
 need(len(defs)==1 and defs[0][0]<i and defs[0][1]['value']==expected,'rank is not exact n-1')
 z=[r for r in rows if r.get('op')=='assign' and r['value']=={'op':'eq','type':'u8','lhs':{'copy':0},'rhs':{'const':{'type':'u8','bits':0}}}]
 need(len(z)==1,'missing unique zero test')
 # Verify the actual parsed control regions. Recursion must be in the false
 # arm of n==0; no recursive calls in the terminal arm or outside.
 ast,count=k.tree(rows[1+2+h['variables']:-1]);need(rows[-1]=={'complete':count},'recursive statement count')
 def collect(items):
    data=[]
    for x,*children in items:
        data.append(x)
        if x['op'] in ('block','loop'):data.extend(collect(children[0]))
        elif x['op']=='cond':data.extend(collect(children[0]));data.extend(collect(children[1]))
        else:need(x['op']!='switch','only observed branch recurrence')
    return data
 matching=[t for t in ast if t[0].get('op')=='cond' and t[0]['test']=={'copy':z[0]['dst']}]
 need(len(matching)==1,'zero test not top-level conditional')
 cond=matching[0];yes,no=collect(cond[1]),collect(cond[2])
 need(c not in yes and c in no and sum(x.get('op')=='direct_call' for x in no)==1,'self edge outside nonzero arm')
 need(any(r.get('op')=='assign' and r['value']=={'op':'operand','value':{'copy':1}} for r in yes) or any(r.get('op')=='return' and r['value']=={'copy':1} for r in yes),'zero rank not bias return')
 need(any(r.get('op')=='assign' and r['value'].get('op')=='add_strict' and r['value']['type']=='u16' for r in no[no.index(c)+1:]),'missing non-tail checked recurrence')
 return {'call_row':i,'rank_local':rank,'decrement_row':defs[0][0],'base_test_local':z[0]['dst'],'nonzero_false_arm':True,'unchanged_bias':True,'non_tail_checked_add':True}
class Rec(old.Graph):
 def __init__(self,rows,pin,helper_header,trace):
    h=rows[0];need(h==pin and h['kind']=='source-only' and h['target_authorized'] is False and h['terms']==0,'unbound recursion packet')
    self.helper=h==helper_header;self.helper_id=helper_header['item'];self.trace=trace
    self.signature=(['u8','u16'],'u16') if self.helper else ([],'u8')
    params,result=self.signature;need(h['result']==result,'result signature')
    self.params=len(params);start=1+self.params
    need(rows[1:start]==[{'formal':t} for t in params],'formal order')
    n=k.nat(h['variables'],96);ds=rows[start:start+n];need(len(ds)==n and all(set(r)=={'local'} for r in ds),'local vector')
    self.types=[self.ty(t) for t in params+[r['local'] for r in ds]];self.t=len(self.types);self.ast,c=k.tree(rows[start+n:-1]);need(rows[-1]=={'complete':c},'statement count')
 def seq(self,items,labels=()):
    c=b''
    for item in items:
        r=item[0];q=r['op']
        if q=='return':
            k.fields(r,'op','value');c+=self.want(r['value'],self.signature[1])+b'\x0f'
        elif q=='direct_call':
            k.fields(r,'op','callee','dst','args','generic_args');need(r['callee']==self.helper_id and r['generic_args']==[] and len(r['args'])==2,'unbound recursive edge')
            d=k.nat(r['dst'],self.t-1);need(self.types[d]=='u16','return width')
            n=self.want(r['args'][0],'u8');b=self.want(r['args'][1],'u16')
            c+=n+put(self.t)+b+put(self.t+1)
            if self.helper:c+=rank_fault(get(0),get(self.t),get(1),get(self.t+1))+IF+TRAP+END
            c+=get(self.t)+get(self.t+1)+op(0x10,0)+put(d)
            if self.trace:
                c+=E+IF+G+K(8000)+b'\x4f'+IF+TRAP+END
                addr=G+K(12)+b'\x6c'
                c+=addr+K(0 if self.helper else 1)+b'\x36\x02\x00'
                c+=addr+get(self.t)+get(self.t+1)+K(8)+b'\x74\x72\x36\x02\x04'
                c+=addr+get(d)+b'\x36\x02\x08'+G+K(1)+b'\x6a'+GS+END
        else:
            # Graph.seq delegates non-call/non-return to K41's structured
            # scope lowering, calling this method recursively for nested regions.
            c+=k.Lower.seq(self,[item],labels)
    return c
 def function(self):return w.body(self.t-self.params+2,self.seq(self.ast)+TRAP)
def assemble(types,ft,funcs,exp,other):
 def vec(xs):return u(len(xs))+b''.join(xs)
 sec={1:vec(types),3:vec(ft),7:vec(exp),10:vec(funcs),**other}
 return b'\x00asm\x01\x00\x00\x00'+b''.join(bytes([j])+u(len(v))+v for j,v in sorted(sec.items()))
def link(h,m,p,tag,trace):
 rank_proof(h,p);hp=p['helper']['header'];mp=p['cases'][tag]['header']
 a=Rec(h,hp,hp,trace);b=Rec(m,mp,hp,trace)
 funcs=[a.function(),b.function()];types=[b'\x60\x02\x7f\x7f\x01\x7f',b'\x60\x00\x01\x7f'];ft=[u(0),u(1),u(0),u(1)]
 guard=(K(0)+ES if trace else b'')+old.guard(0,'u8')+old.guard(1,'u16')+b'\x72'+IF+TRAP+END+get(0)+get(1)+op(0x10,0)
 funcs.append(w.body(0,guard));exp=[w.export('sum',2),w.export('main',3)]
 if trace:funcs.append(w.body(1,K(0)+GS+K(1)+ES+op(0x10,1)+put(0)+K(0)+ES+get(0)))
 else:funcs.append(w.body(0,op(0x10,1)))
 other={}
 if trace:
    types.append(b'\x60\x01\x7f\x01\x7f');ft.extend([u(1),u(2),u(2),u(2)])
    exp.extend(w.export(n,i) for n,i in [('trace_len',4),('trace_edge',5),('trace_args',6),('trace_result',7)])
    other={5:b'\x01\x01\x02\x02',6:b'\x02\x7f\x01'+K(0)+END+b'\x7f\x01'+K(0)+END}
    funcs.append(w.body(0,G))
    for off in (0,4,8):funcs.append(w.body(0,get(0)+G+b'\x4f'+IF+TRAP+END+get(0)+K(12)+b'\x6c\x28\x02'+u(off)))
 return assemble(types,ft,funcs,exp,other)
def guard_diagnostic():
 # Separate synthetic diagnostic only, not upstream compiler material:
 # directly exercise the same real emitted rank guard on parent/child ranks and biases.
 sig=b'\x60\x04\x7f\x7f\x7f\x7f\x01\x7f'
 c=old.guard(0,'u8')+old.guard(1,'u8')+b'\x72'+old.guard(2,'u16')+b'\x72'+old.guard(3,'u16')+b'\x72'+IF+TRAP+END
 c+=rank_fault(get(0),get(1),get(2),get(3))+IF+TRAP+END+K(1)
 return assemble([sig],[u(0)],[w.body(0,c)],[w.export('probe_rank',0)],{})
def main(dest):
 dest.mkdir(parents=True,exist_ok=False)
 p=json.loads(Path(__file__).with_name('pins.json').read_bytes());need(p['archive']==PIN and p['source_witness_verified'] is True,'unbound source witness')
 z=w.zip_read(R/'k50/evidence/native.zip',PIN);need(z.read('terminal.tsv')==b'complete\t0\n','incomplete source witness')
 seen=set()
 for l in z.read('SHA256SUMS').decode().splitlines():
    h,f=l.split('  ',1);need(f not in seen and w.sha(z.read(f))==h,'wrong signed manifest');seen.add(f)
 need(seen==set(z.namelist())-{'terminal.tsv','SHA256SUMS'},'unlisted source receipt')
 def packet(tag,meta):
    for name,ext in [('source','.rt'),('mir','.mir'),('typed','.jsonl')]:
        b=z.read(tag+ext);need(w.sha(b)==meta[name],'changed actual recursive packet');(dest/(tag+ext)).write_bytes(b)
    need(z.read(tag+'.status')==b'0\n' and not z.read(tag+'.stderr') and not z.read(tag+'.debug.stderr'),'typed export failed')
    return [json.loads(r) for r in z.read(tag+'.jsonl').splitlines()]
 h=packet('helper',p['helper']);proof=rank_proof(h,p);need(proof['rank_local']==p['recurrence_observed']['rank_local'] and proof['call_row']==p['recurrence_observed']['recursive_call_row'],'rank gate receipt mismatch')
 (dest/'rank-proof.json').write_text(json.dumps(proof,indent=2)+'\n')
 for tag in ('helper','driver'):need(z.read(tag+'.rt')==(R/f'k50/{tag}.rt').read_bytes(),'source pin')
 cases={}
 for tag,status in [('exact','returned 61'),('wrong_first','returned 4'),('wrong_tail','returned 8'),('overflow_max','faulted: Overflow'),('overflow_inner','faulted: Overflow')]:
    meta=p['cases'][tag];m=packet(tag,meta);cases[tag]=m
    lines=z.read(tag+'.interp.status').decode().splitlines();need(lines[0]==status and lines[1:]==meta['official_stack'],'official interpreter status/stack mismatch')
    elf=z.read(tag+'.native.elf');need(w.sha(elf)==meta['native'] and elf[18:20]==b'\x3e\x00','unbound native ELF')
    rc=int(z.read(tag+'.native.status'));need(rc==meta['native_exit'],'unbound native exit')
    if status.startswith('faulted'):need(meta['native_fault_equivalence']!='not_applicable','native fault boundary missing')
    for mode,t in [('plain',False),('trace',True)]:(dest/f'{tag}-{mode}.wasm').write_bytes(link(h,m,p,tag,t))
    if platform.machine()=='x86_64':
        ep=dest/(tag+'.elf');ep.write_bytes(elf);ep.chmod(0o700);r=subprocess.run([str(ep.resolve())],capture_output=True,timeout=10)
        actual=r.returncode if r.returncode>=0 else 128-r.returncode;need(actual==rc,'fresh native differs')
        if status.startswith('returned'):need(not r.stdout and not r.stderr,'unexpected positive native stream')
        (dest/(tag+'.native-run.json')).write_text(json.dumps({'exit':actual,'raw_returncode':r.returncode,'stdout_hex':r.stdout.hex(),'stderr_hex':r.stderr.hex(),'sha256':meta['native'],'official_interpreter':status,'native_fault_equivalence':meta['native_fault_equivalence']})+'\n')
 (dest/'rank-diagnostic.wasm').write_bytes(guard_diagnostic())
 old.prev_regression(dest)
 older=json.loads((dest/'prior-wasm-regression.json').read_bytes());need(len(older)==30,'missing earlier binary regression')
 z49=w.zip_read(R/'k49/evidence/x86_64.zip','fb57279a89e3abac62c5734cafeb9e64176b187705b98eefdc4066af211f9085')
 p49=w.zip_read(R/'k48/evidence/native.zip','4be63b7ad68b80e471ed0f98c7841281967f9b98e0b586e77db86eafa30e10c2')
 pins49=json.loads((R/'k49/pins.json').read_bytes())
 leaf=[json.loads(r) for r in p49.read('leaf.jsonl').splitlines()];bridge=[json.loads(r) for r in p49.read('bridge.jsonl').splitlines()]
 for tag in ('exact','wrong_route','wrong_tail','cast_fault','leaf_overflow','bridge_overflow'):
    m49=[json.loads(r) for r in p49.read(tag+'.jsonl').splitlines()]
    for mode,t in [('plain',False),('trace',True)]:
        fn=f'{tag}-{mode}.wasm';b=old.link(leaf,bridge,m49,pins49,tag,t);need(b==z49.read(fn),'previous acyclic graph target changed');older[f'49/{fn}']=w.sha(b)
 need(len(older)==42,'older regression count');(dest/'prior-wasm-regression.json').write_text(json.dumps(older,sort_keys=True)+'\n')
 m=cases['exact'];i=proof['call_row'];di=proof['decrement_row'];dr=next(j for j,r in enumerate(m) if r.get('op')=='direct_call')
 mut={}
 for name,idx,patch,in_helper in [
    ('same_rank',i,{'args':[{'copy':0},{'copy':1}]},True),
    ('rank_decrement_zero',di,{'value':dict(h[di]['value'],rhs={'const':{'type':'u8','bits':0}})},True),
    ('rank_decrement_two',di,{'value':dict(h[di]['value'],rhs={'const':{'type':'u8','bits':2}})},True),
    ('changed_bias',i,{'args':[h[i]['args'][0],{'const':{'type':'u16','bits':0}}]},True),
    ('recursive_backedge_to_main',i,{'callee':p['cases']['exact']['header']['item']},True),
    ('unknown_callee',dr,{'callee':'1'},False),('driver_wrong_args',dr,{'args':m[dr]['args'][::-1]},False),('generic_recursion',i,{'generic_args':[0]},True)]:
    hh,mm=copy.deepcopy(h),copy.deepcopy(m);(hh if in_helper else mm)[idx].update(patch)
    try:link(hh,mm,p,'exact',True)
    except ValueError as e:mut[name]={'row':idx,'helper':in_helper,'patch':patch,'error':str(e)}
    else:raise ValueError('accepted malformed recurrence '+name)
 (dest/'negative-admission.json').write_text(json.dumps(mut,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]))
