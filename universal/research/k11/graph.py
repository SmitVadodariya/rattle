"""Finite direct call graph for the real std boundary. Dynamic calls, intrinsics and depth limits reported."""
import collections,hashlib,json,os,re,shlex,subprocess
from pathlib import Path
r=Path(os.environ['K11_RECEIPT']);stage=Path(os.environ['K11_STAGE']);cage=shlex.split(os.environ['RUN_UNDER'])
indices={}
for p in r.glob('*.symbols.tsv'):
 for line in p.read_text().splitlines():
  kind,key,name=line.split('\t',2)
  if kind=='F': indices.setdefault(key,[]).append((p.name[:-12],name))
seeds={'18098866507862808553','7110896757933255108','6398986158624374419','14691891135743831907','3148418081449362541','7988871752271903412'}
entry=(r/'original040.txt').read_text();direct=re.findall(r'^DIRECT:(\d+)$',entry,re.M); assert len(direct)==22 and seeds<=set(direct) and 'total_statements=122' in entry
out=r/'functions';out.mkdir();q=collections.deque((x,0) for x in sorted(seeds));seen={};unmapped={};src={}
while q:
 k,depth=q.popleft()
 if k in seen or k in unmapped:continue
 matches=indices.get(k,[])
 if len(matches)!=1:
  unmapped[k]={'why':'source table unresolved or ambiguous','entries':matches};continue
 lib,name=matches[0]; assert lib in {'core','std','os','alloc','heap','access','global'}
 if len(seen)>=72:unmapped[k]={'why':'72-function extraction budget','name':name};continue
 run=subprocess.run([*cage,str(stage/'wasmreader'),'entry',str(stage/(lib+'.mir')),name],capture_output=True,timeout=45,check=True)
 raw=run.stdout.decode(); assert re.search(r'^entry=[^\n]+\titem='+k+r'\t',raw,re.M) and 'total_statements=' in raw
 (out/(k+'.txt')).write_text(raw)
 edges=re.findall(r'^DIRECT:(\d+)$',raw,re.M); dynamic=[x for x in raw.splitlines() if ':Call(' in x and 'Function(ItemId' not in x]; intrinsic=[x for x in raw.splitlines() if 'Intrinsic(' in x]
 seen[k]={'name':name,'lib':lib,'depth':depth,'stmt':int(re.search(r'total_statements=(\d+)',raw)[1]),'direct':list(dict.fromkeys(edges)),'dynamic_calls':dynamic,'intrinsics':intrinsic,'mir_sha256':hashlib.sha256(raw.encode()).hexdigest()}
 if depth<2:q.extend((child,depth+1) for child in seen[k]['direct'] if child not in seen)
 else:
  for child in seen[k]['direct']:src.setdefault(child,[]).append(k)
leaves={k:{'name':indices.get(k,[]),'parents':v} for k,v in src.items() if k not in seen}
payload={'scope':'direct calls to depth 2 from six actual original main std/output/drop roots; indirect calls unresolved, not execution','entry_sites':len(direct),'roots':sorted(seeds),'functions':seen,'unresolved_or_budget':unmapped,'beyond_depth':leaves}
assert seeds <= seen.keys() and all(seen[x]['stmt']>0 for x in seeds)
(r/'graph.json').write_text(json.dumps(payload,indent=2,sort_keys=True))
print('Actual functions',len(seen),'unmapped',len(unmapped),'depth-limited',len(leaves),'indirect call sites',sum(len(v['dynamic_calls']) for v in seen.values()))
