from pathlib import Path
import json,sys,hashlib
p=Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest()
def read(tag,name,params,result):
 rows=[json.loads(x) for x in (p/(tag+'.jsonl')).read_bytes().splitlines()]
 assert (p/(tag+'.status')).read_bytes()==b'0\n' and not (p/(tag+'.stderr')).read_bytes() and not (p/(tag+'.debug.stderr')).read_bytes()
 h=rows[0];assert h['name']==name and h['kind']=='source-only' and h['target_authorized'] is False and h['result']==result
 assert rows[1:1+len(params)]==[{'formal':t} for t in params] and sum('formal' in r for r in rows)==len(params)
 return rows
def hashes(tag,r):return {'source':sha((p/(tag+'.rt')).read_bytes()),'mir':sha((p/(tag+'.mir')).read_bytes()),'typed':sha((p/(tag+'.jsonl')).read_bytes()),'header':r[0],'rows':len(r),'statements':r[-1]['complete']}
h=read('helper','arraylib::edit',['u8','u16'],'u16')
iden=h[0]['item'];assert iden!='5209923313332352725'
terms=[r['term'] for r in h if 'term' in r]
assert any('array' in t for t in terms),'not an authentic typed array'
scopes=[r for r in h if r.get('op')=='storage'];assert scopes,'no actual storage scope'
stores=[r for r in h if r.get('op')=='store'];loads=[r['value'] for r in h if r.get('op')=='assign' and r['value']['op']=='load']
assert stores and loads,'no actual array memory operations'
assert any(any('element' in q for q in r['place']['project']) for r in stores),'no dynamic indexed store'
assert any(any('element' in q for q in r['place']['project']) for r in loads),'no dynamic indexed load'
o={'helper':hashes('helper',h),'geometry':{'terms':terms,'storage':scopes,'stores':stores,'loads':loads},'cases':{}}
src=(p/'driver.rt').read_bytes()
for tag,expected in [('exact',71),('wrong_index',4),('wrong_fallback',5),('overflow','Overflow')]:
 r=read(tag,'listall::main',[],'u8');cs=[x for x in r if x.get('op')=='direct_call']
 assert len(cs)==(4 if type(expected)is int else 1) and all(x['callee']==iden and x['generic_args']==[] and len(x['args'])==2 for x in cs)
 s=src
 if tag=='wrong_index':s=src.replace(b'arraylib::edit(i, seed)',b'arraylib::edit(1u8, seed)',1)
 elif tag=='wrong_fallback':s=src.replace(b'arraylib::edit(4u8, 0u16) != 999u16',b'arraylib::edit(4u8, 0u16) != 998u16',1)
 elif tag=='overflow':s=b'fn main() -> u8 { let v = arraylib::edit(3u8, 65535u16); if v == 0u16 { 41 } else { 43 } }\n'
 assert (p/(tag+'.rt')).read_bytes()==s
 elf=(p/(tag+'.native.elf')).read_bytes();assert elf[18:20]==b'\x3e\x00'
 rc=int((p/(tag+'.native.status')).read_text());st=(p/(tag+'.interp.status')).read_text().splitlines();assert st
 if type(expected)is int:
  assert st==[f'returned {expected}'] and rc==expected
  assert not any((p/(tag+'.'+f)).read_bytes() for f in ['native.out','native.err','interp.out','interp.err'])
  parity='not_applicable'
 else:
  assert st[0]=='faulted: Overflow' and rc not in (124,137) and any('in arraylib::edit at [' in f for f in st[1:])
  parity='FAIL_NATIVE_RETURNED_WHILE_INTERPRETER_FAULTED' if rc in (41,43) else 'NOT_PROVEN_EQUIVALENT'
 o['cases'][tag]=dict(hashes(tag,r),native=sha(elf),native_exit=rc,official_interpreter=st[0],official_stack=st[1:],native_fault_equivalence=parity,call_sites=len(cs))
o['source_witness_verified']=True
(p/'gate.json').write_text(json.dumps(o,indent=2)+'\n');print(json.dumps(o,indent=2))
