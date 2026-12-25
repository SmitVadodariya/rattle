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
assert terms==[{'type':'u16'},{'extent':4},{'array':[0,1]}],'not exact u16[4] typed geometry'
assert h[0]['variables']==21 and h[0]['terms']==3 and h[-1]=={'complete':26}
locals_=[r['local'] for r in h if 'local' in r];assert len(locals_)==21
types=['u8','u16']+locals_;assert types[3]=='nonnull' and types[21]=='nonnull' and types[7]=={'term':2}
scope=[i for i,r in enumerate(h) if r.get('op')=='storage'];ends=[i for i,r in enumerate(h) if r.get('op')=='end_storage']
assert len(scope)==len(ends)==1 and h[scope[0]]=={'op':'storage','dst':3,'type':{'term':2}} and scope[0]<ends[0]
lo,hi=scope[0],ends[0]
root={'local':3,'type':{'term':2},'project':[]};scalar={'local':21,'type':'u16','project':[]}
c=lambda x,t='u16':{'const':{'type':t,'bits':x}}
construct={'op':'assign','dst':7,'value':{'op':'construct','variant':0,'type':{'term':2},'args':[c(x) for x in [11,22,33,44]]}}
init={'op':'store','place':root,'value':{'copy':7}}
assert h.count(construct)==h.count(init)==1
ci,ii=h.index(construct),h.index(init);assert ii==ci+1 and lo<ci<ii<hi
addrs=[(i,r) for i,r in enumerate(h) if r.get('op')=='assign' and r['value']['op']=='address_of']
assert len(addrs)==2
consumers=[{'op':'store','place':scalar,'value':{'copy':1}}, {'op':'assign','dst':10,'value':{'op':'load','place':scalar}}]
edges=[]
for (ar,r),local,source,consumer in zip(addrs,[8,11],[0,4],consumers):
 expected={'op':'assign','dst':21,'value':{'op':'address_of','place':{'local':3,'type':{'term':2},'project':[{'element':{'copy':local}}]}}}
 cast={'op':'assign','dst':local,'value':{'op':'cast','from':'u8','to':'uword','value':{'copy':source}}}
 assert r==expected and h[ar-1]==cast and h[ar+1]==consumer and ii<ar<ar+1<hi
 edges.append({'index_cast_row':ar-1,'address_row':ar,'scalar_consumer_row':ar+1,'index_local':local,'index_source':source,'derived_local':21,'operation':consumer})
assert sum(r.get('op')=='store' for r in h)==2
assert sum(r.get('op')=='assign' and r['value']['op']=='load' for r in h)==1
assert not any(r.get('op')=='direct_call' for r in h)
# Proven exact restricted root/derived pointer uses: no copy/export or other consumer.
def references(v,key,n):
 if isinstance(v,dict):return sum((k==key and x==n)+references(x,key,n) for k,x in v.items())
 if isinstance(v,list):return sum(references(x,key,n) for x in v)
 return 0
assert sum(references(r,'copy',21) for r in h)==0 and sum(references(r,'copy',3) for r in h)==0
assert {i for i,r in enumerate(h) if references(r,'local',21)}=={ar+1 for ar,_ in addrs}
assert {i for i,r in enumerate(h) if references(r,'local',3)}=={ii,*(ar for ar,_ in addrs)}
g={'op':'assign','dst':6,'value':{'op':'ge','type':'u8','lhs':{'copy':0},'rhs':c(4,'u8')}}
gi=h.index(g);assert h[gi+1:gi+5]==[{'op':'cond','test':{'copy':6}},{'op':'return','value':c(999)},{'op':'else'},{'op':'end_cond'}] and gi<ci
q={'op':'assign','dst':9,'value':{'op':'lt','type':'u8','lhs':{'copy':4},'rhs':c(4,'u8')}}
qi=h.index(q);assert h[qi+1]=={'op':'cond','test':{'copy':9}} and h[qi-1]=={'op':'loop'}
advance={'op':'assign','dst':4,'value':{'op':'add_strict','type':'u8','lhs':{'copy':4},'rhs':c(1,'u8')}}
adv=h.index(advance);assert qi<addrs[1][0]<adv<hi and h[adv+1:adv+6]==[{'op':'else'},{'op':'exit','depth':1},{'op':'end_cond'},{'op':'end_loop'},{'op':'end_block'}]
o={'helper':hashes('helper',h),'geometry':{'terms':terms,'root_storage_local':3,'extent':4,'element':'u16','storage_rows':[lo,hi],'initialization_rows':[ci,ii],'derived_edges':edges,'guard_row':gi,'loop_test_row':qi,'loop_advance_row':adv,'derived_pointer_escape':False},'cases':{}}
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
