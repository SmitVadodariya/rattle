"""Refuse partial/unsupported exports; check the sole genuine source mutation."""
from pathlib import Path
import hashlib,json,sys
P=Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest()
def need(c,m):
    if not c:raise ValueError(m)
data=[]
for name,mh in [('exact','83cb8a0e9cb8d2306db9ab3560830faddd02862a5078d54c8ca905cdd926424a'),('wrong','c09f7b81d569a2f259f20453818aed7ba0188e4cb7482a2a73808fb4bbf3f90c')]:
    need(sha((P/(name+'-wrapper.mir')).read_bytes())==mh,'unbound MIR')
    need((P/(name+'.status')).read_bytes()==b'0\n' and not (P/(name+'.stderr')).read_bytes(),'official typed reader failed; inspect preserved stderr')
    rows=[json.loads(l) for l in (P/(name+'.jsonl')).read_text().splitlines()]
    h=rows[0];need(h['kind']=='source-only' and h['name']=='listall::main' and h['target_authorized'] is False,'function identity')
    need('complete' in rows[-1] and rows[-1]['complete']>0,'incomplete tree')
    ops=[r['op'] for r in rows if 'op' in r];need('loop' in ops and ops.count('direct_call')>=2 and 'return' in ops,'no observed source control flow')
    data.append(rows)
a,b=data
def diffs(x,y,path=()):
    if type(x)!=type(y):return [(path,x,y)]
    if isinstance(x,dict):
        need(x.keys()==y.keys(),'row shape mutation');return [d for k in x for d in diffs(x[k],y[k],path+(k,))]
    if isinstance(x,list):
        need(len(x)==len(y),'row count changed');return [d for i,(v,w) in enumerate(zip(x,y)) for d in diffs(v,w,path+(i,))]
    return [] if x==y else [(path,x,y)]
delta=diffs(a,b);need(len(delta)==1 and delta[0][1:]==(1,2),'expected only wrong inner case 1->2')
p=delta[0][0];print(json.dumps({'function':a[0]['name'],'statement_count':a[-1]['complete'],'json_rows':len(a),'delta_path':p,'evidence_only':True}))
(P/'typed-delta.json').write_text(json.dumps({'change':delta,'head':a[0],'statement_count':a[-1]['complete']},indent=2)+'\n')
