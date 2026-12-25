from pathlib import Path
import json,sys,hashlib
p=Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest()
a={};original=(p/'case.rt').read_bytes()
for mode,rc in [('exact',29),('wrong_loop',4),('wrong_tail',7)]:
    src=(p/(mode+'.rt')).read_bytes();needle=b'Some(1) =>';assert original.count(needle)==3
    if mode=='wrong_loop':want=original.replace(needle,b'Some(2) =>',1)
    elif mode=='wrong_tail':want=b'Some(2) =>'.join(original.rsplit(needle,1))
    else:want=original
    assert src==want and ((p/(mode+'.native.elf')).read_bytes()[18:20]==b'\x3e\x00')
    assert (p/(mode+'.native.status')).read_bytes()==f'{rc}\n'.encode()
    assert (p/(mode+'.interp.status')).read_bytes()==f'returned {rc}\n'.encode()
    assert (p/(mode+'.status')).read_bytes()==b'0\n'
    assert all(not (p/(mode+'.'+f)).read_bytes() for f in ['stderr','native.err','native.out','interp.err','interp.out','debug.stderr'])
    types=(p/(mode+'.jsonl')).read_bytes();mir=(p/(mode+'-wrapper.mir')).read_bytes()
    rows=[json.loads(x) for x in types.splitlines()]
    assert rows[0]['item']=='5209923313332352725' and rows[0]['result']=='u8' and rows[0]['target_authorized'] is False
    assert rows[-1].get('complete',0)>41 and sum(r.get('op')=='loop' for r in rows)==2
    assert sum(r.get('op')=='direct_call' for r in rows)==3
    assert sum(r.get('value',{}).get('op')=='mul_strict' for r in rows if r.get('op')=='assign')>=1
    a[mode]={'source':sha(src),'mir':sha(mir),'typed':sha(types),'native':sha((p/(mode+'.native.elf')).read_bytes()),'result':rc,'header':rows[0],'rows':len(rows),'statements':rows[-1]['complete']}
print(json.dumps(a,indent=2));(p/'gate.json').write_text(json.dumps(a,indent=2)+'\n')
