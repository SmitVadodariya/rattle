"""Verify all official source moments are present for this one pinned, straight-line caller."""
import json,sys
from pathlib import Path
from collections import Counter

def require(ok,why):
    if not ok: raise ValueError(why)

def check(data):
    ds=[x for x in data if x['kind']=='moment-domain']; require(len(ds)==1,'source domain'); d=ds[0]
    n=d['points']; require(0<n<=128 and 0<d['variables']<=128,'bounded domain')
    require(0<d['main_end']<=d['cancel_start']<=n,'invalid region bounds')
    ms=[x for x in data if x['kind']=='loan-moment']; require(len(ms)==3*n,'incomplete moments')
    require({(x['p'],x['phase']) for x in ms}=={(i,t) for i in range(n) for t in range(3)},'duplicate or missing point')
    for x in ms:
        require(all(type(x[k]) is bool for k in ('hidden','given','call_origin_has_atom','call_origin_live')),'invalid flags')
        require(type(x['live_holders']) is int and 0<=x['live_holders']<=128,'invalid holder count')
        require(not x['given'] and not x['hidden'],'escape or hidden holder')
    ss={i:{x['statement'] for x in ms if x['p']==i} for i in range(n)}; require(all(len(v)==1 for v in ss.values()),'changing statement')
    kinds={i:next(iter(v)) for i,v in ss.items()}; call=d['call_point']; require(kinds[call]=='call' and list(kinds.values()).count('call')==1,'not one call')
    require(not set(kinds.values()) & {'branch','switch','loop','await'},'outside straight-line caller')
    returns=[i for i,k in kinds.items() if k=='return']; require(len(returns)==1,'return shape')
    require(all(not x['live_holders'] for x in ms if x['p'] in returns),'holder at return')
    snap={x['phase']:x for x in ms if x['p']==call};require(snap[1]['call_origin_has_atom'] and snap[2]['call_origin_has_atom'],'lost K30 atom observation')
    return {'points':n,'moments':len(ms),'call_point':call,'return_points':returns,'statements':dict(Counter(kinds.values())),'call_moments':[snap[t] for t in range(3)],'live_holder_points':[[x['p'],x['phase'],x['live_holders']] for x in ms if x['live_holders']], 'hidden_holder_or_given_to_caller':False,'portable_borrow_authorized':False}

if __name__=='__main__':
    data=[json.loads(s) for s in Path(sys.argv[1]).read_text().splitlines()]; result=check(data)
    for kind in ('missing','given','holder'):
        rows=[dict(x) for x in data]; target=next(x for x in rows if x['kind']=='loan-moment' and x['statement']=='return')
        if kind=='missing': rows.remove(target)
        elif kind=='given': target['given']=True
        else: target['live_holders']=1
        try: check(rows)
        except ValueError: pass
        else: raise RuntimeError('negative control accepted: '+kind)
    result['rejected_receipt_mutations']=3
    print(json.dumps(result,indent=2))
