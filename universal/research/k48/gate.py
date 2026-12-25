from pathlib import Path
import sys,json,hashlib
p=Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest()
def read(tag,name,params,result):
 rows=[json.loads(l) for l in (p/(tag+'.jsonl')).read_bytes().splitlines()]
 assert (p/(tag+'.status')).read_bytes()==b'0\n' and not (p/(tag+'.stderr')).read_bytes() and not (p/(tag+'.debug.stderr')).read_bytes()
 h=rows[0];assert h['name']==name and h['kind']=='source-only' and h['target_authorized'] is False and h['terms']==0 and h['result']==result
 assert rows[1:1+len(params)]==[{'formal':t} for t in params] and sum('formal' in r for r in rows)==len(params)
 assert rows[-1]['complete']>0
 return rows
def calls(rows):return [r for r in rows if r.get('op')=='direct_call']
def hashes(tag,rows):return {'source':sha((p/(tag+'.rt')).read_bytes()),'mir':sha((p/(tag+'.mir')).read_bytes()),'typed':sha((p/(tag+'.jsonl')).read_bytes()),'header':rows[0],'statements':rows[-1]['complete'],'rows':len(rows)}
leaf=read('leaf','mixlib::mix',['u8','u16'],'u16');lh=hashes('leaf',leaf)
assert lh['mir']=='6e72ccde319f42a812dcb89cce05bd9a2d9897b64fe907a1796fb981928035ba' and lh['typed']=='aa7013cb16ff95f9f6326a0716d2d803460d7f24c7f32934bd4209a2d21b48cf' and not calls(leaf)
a=leaf[0]['item'];assert a=='12657741053890004266'
bridge=read('bridge','route::adjust',['i8','u16'],'i16');b=bridge[0]['item'];assert b not in (a,'5209923313332352725')
assert len(calls(bridge))==1;assert calls(bridge)[0]['callee']==a and len(calls(bridge)[0]['args'])==2 and calls(bridge)[0]['generic_args']==[]
out={'leaf':lh,'bridge':hashes('bridge',bridge),'graph':{a:[],b:[a],'5209923313332352725':[a,b]},'cases':{}}
src=(p/'driver.rt').read_bytes();fault_parity=True
for tag,want in [('exact',51),('wrong_route',4),('wrong_tail',5),('cast_fault','LossyCast'),('leaf_overflow','Overflow'),('bridge_overflow','Overflow')]:
 r=read(tag,'listall::main',[],'u8');cs=calls(r)
 assert len(cs)==(4 if type(want)is int else 1)
 assert all(x['callee'] in (a,b) and len(x['args'])==2 and x['generic_args']==[] for x in cs)
 if type(want)is int:assert [x['callee'] for x in cs].count(b)==3 and [x['callee'] for x in cs].count(a)==1
 else:assert cs[0]['callee']==b
 s=src
 if tag=='wrong_route':s=src.replace(b'route::adjust(a as i8, b)',b'route::adjust(0i8, b)',1)
 elif tag=='wrong_tail':s=src.replace(b'!= -2575i16',b'!= -2574i16',1)
 elif type(want)is not int:
  x,y={'cast_fault':(1,7000),'leaf_overflow':(1,14000),'bridge_overflow':(127,6477)}[tag]
  s=f'fn main() -> u8 {{ let v = route::adjust({x}i8, {y}u16); if v == 0i16 {{ 41 }} else {{ 43 }} }}\n'.encode()
 assert (p/(tag+'.rt')).read_bytes()==s
 elf=(p/(tag+'.native.elf')).read_bytes();assert elf[18:20]==b'\x3e\x00'
 rc=int((p/(tag+'.native.status')).read_text());status=(p/(tag+'.interp.status')).read_text().splitlines();assert status
 if type(want)is int:
  assert status==[f'returned {want}'] and rc==want
  assert all(not (p/(tag+'.'+f)).read_bytes() for f in ['native.out','native.err','interp.out','interp.err'])
  parity='not_applicable'
 else:
  assert status[0]==f'faulted: {want}' and rc not in (124,137)
  assert 'in route::adjust at [' in '\n'.join(status[1:]) and 'in listall::main at [' in status[-1]
  if tag=='leaf_overflow':assert any('in mixlib::mix at [' in f for f in status[1:])
  # A native return is explicit divergence, never hidden by source/witness gate.
  parity='FAIL_NATIVE_RETURNED_WHILE_INTERPRETER_FAULTED' if rc in (41,43) else 'NOT_PROVEN_EQUIVALENT'
  fault_parity=False
 out['cases'][tag]=dict(hashes(tag,r),native=sha(elf),native_exit=rc,official_interpreter=status[0],official_stack=status[1:],call_sites=len(cs),native_fault_equivalence=parity)
out['source_witness_verified']=True;out['native_fault_equivalence']='FAIL_OR_UNPROVEN' if not fault_parity else 'not_applicable'
(p/'gate.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
