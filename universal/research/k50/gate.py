from pathlib import Path
import sys,json,hashlib
p=Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest()
def read(tag,n,f,r):
 rows=[json.loads(x) for x in (p/(tag+'.jsonl')).read_bytes().splitlines()];h=rows[0]
 assert (p/(tag+'.status')).read_bytes()==b'0\n' and not (p/(tag+'.stderr')).read_bytes() and not (p/(tag+'.debug.stderr')).read_bytes()
 assert h['name']==n and h['kind']=='source-only' and h['target_authorized'] is False and h['terms']==0 and h['result']==r
 assert rows[1:1+len(f)]==[{'formal':t} for t in f] and sum('formal' in row for row in rows)==len(f)
 return rows
def hashes(tag,r):return {'source':sha((p/(tag+'.rt')).read_bytes()),'mir':sha((p/(tag+'.mir')).read_bytes()),'typed':sha((p/(tag+'.jsonl')).read_bytes()),'header':r[0],'rows':len(r),'statements':r[-1]['complete']}
def calls(r):return [(i,x) for i,x in enumerate(r) if x.get('op')=='direct_call']
h=read('helper','recfold::sum',['u8','u16'],'u16');ident=h[0]['item']
assert ident!='5209923313332352725'
cs=calls(h);assert len(cs)==1
i,call=cs[0]
assert call['callee']==ident and call['generic_args']==[] and len(call['args'])==2
assert call['args'][1]=={'copy':1}
rank=call['args'][0]['copy'];defines=[(j,r) for j,r in enumerate(h) if r.get('op')=='assign' and r['dst']==rank]
assert len(defines)==1;assert defines[0][0]<i
assert defines[0][1]['value']=={'op':'sub_strict','type':'u8','lhs':{'copy':0},'rhs':{'const':{'type':'u8','bits':1}}}
assert any(r.get('op')=='assign' and r['value']=={'op':'eq','type':'u8','lhs':{'copy':0},'rhs':{'const':{'type':'u8','bits':0}}} for r in h)
assert any(r.get('op')=='assign' and r['value'].get('op')=='add_strict' and j>i for j,r in enumerate(h))
o={'helper':hashes('helper',h),'recurrence_observed':{'item':ident,'rank_parameter':0,'rank_local':rank,'decrement_definition_row':defines[0][0],'recursive_call_row':i,'bias_parameter_unchanged':True},'cases':{}}
src=(p/'driver.rt').read_bytes()
for tag,w in [('exact',61),('wrong_first',4),('wrong_tail',8),('overflow_max','Overflow'),('overflow_inner','Overflow')]:
 r=read(tag,'listall::main',[],'u8')
 cs=calls(r);assert len(cs)==(5 if type(w)is int else 1) and all(x['callee']==ident and len(x['args'])==2 and x['generic_args']==[] for _,x in cs)
 want=src
 if tag=='wrong_first':want=src.replace(b'recfold::sum(n as u8, 0u16)',b'recfold::sum(n as u8, 1u16)',1)
 elif tag=='wrong_tail':want=src.replace(b'!= 110u16',b'!= 111u16',1)
 elif type(w)is not int:
  a,b={'overflow_max':(255,32896),'overflow_inner':(2,65535)}[tag]
  want=f'fn main() -> u8 {{ let v = recfold::sum({a}u8, {b}u16); if v == 0u16 {{ 41 }} else {{ 43 }} }}\n'.encode()
 assert (p/(tag+'.rt')).read_bytes()==want
 elf=(p/(tag+'.native.elf')).read_bytes();assert elf[18:20]==b'\x3e\x00'
 rc=int((p/(tag+'.native.status')).read_text());st=(p/(tag+'.interp.status')).read_text().splitlines();assert st
 if type(w)is int:
  assert st==[f'returned {w}'] and rc==w
  assert all(not (p/(tag+'.'+f)).read_bytes() for f in ['native.out','native.err','interp.err','interp.out']);parity='not_applicable'
 else:
  assert st[0]=='faulted: Overflow' and 'in listall::main at [' in st[-1] and any('in recfold::sum at [' in frame for frame in st[1:]);assert rc not in (124,137)
  if tag=='overflow_inner':assert sum('in recfold::sum at [' in f for f in st[1:])>=2
  parity='FAIL_NATIVE_RETURNED_WHILE_INTERPRETER_FAULTED' if rc in (41,43) else 'NOT_PROVEN_EQUIVALENT'
 o['cases'][tag]=dict(hashes(tag,r),native=sha(elf),native_exit=rc,official_interpreter=st[0],official_stack=st[1:],native_fault_equivalence=parity,call_sites=len(cs))
o['source_witness_verified']=True;o['native_fault_equivalence']='FAIL_OR_UNPROVEN'
(p/'gate.json').write_text(json.dumps(o,indent=2)+'\n');print(json.dumps(o,indent=2))
