from pathlib import Path
import sys,json,hashlib
p=Path(sys.argv[1]);sha=lambda x:hashlib.sha256(x).hexdigest()
def read(tag):
    rows=[json.loads(l) for l in (p/(tag+'.jsonl')).read_bytes().splitlines()]
    assert (p/(tag+'.status')).read_bytes()==b'0\n'
    assert not (p/(tag+'.stderr')).read_bytes() and not (p/(tag+'.debug.stderr')).read_bytes()
    assert rows[0]['kind']=='source-only' and rows[0]['target_authorized'] is False and rows[-1]['complete']>0
    return rows
def hashes(tag,rows):
    return {'source':sha((p/(tag+'.rt')).read_bytes()),'mir':sha((p/(tag+'.mir')).read_bytes()),'typed':sha((p/(tag+'.jsonl')).read_bytes()),'header':rows[0],'statements':rows[-1]['complete'],'rows':len(rows)}
helper=read('helper');assert helper[0]['name']=='mixlib::mix' and helper[0]['result']=='u16' and helper[0]['terms']==0
assert helper[1:3]==[{'formal':'u8'},{'formal':'u16'}] and not any(r.get('op')=='direct_call' for r in helper)
ident=helper[0]['item'];assert ident!='5209923313332352725'
out={'helper':hashes('helper',helper),'cases':{}}
s=(p/'driver.rt').read_bytes()
for tag,rc in [('exact',33),('swapped',4),('wrong_high',5)]:
    rows=read(tag);assert rows[0]['name']=='listall::main' and rows[0]['result']=='u8' and rows[0]['terms']==0
    assert not any('formal' in r for r in rows)
    calls=[r for r in rows if r.get('op')=='direct_call'];assert len(calls)==4 and all(r['callee']==ident and r['generic_args']==[] and len(r['args'])==2 for r in calls)
    exp=s
    if tag=='swapped':exp=s.replace(b'mixlib::mix(a as u8, b)',b'mixlib::mix(b as u8, a)',1)
    if tag=='wrong_high':exp=s.replace(b'!= 2571u16',b'!= 2572u16',1)
    assert exp==(p/(tag+'.rt')).read_bytes()
    assert (p/(tag+'.native.elf')).read_bytes()[18:20]==b'\x3e\x00'
    assert (p/(tag+'.native.status')).read_bytes()==f'{rc}\n'.encode()
    assert (p/(tag+'.interp.status')).read_bytes()==f'returned {rc}\n'.encode()
    assert all(not (p/(tag+'.'+n)).read_bytes() for n in ['interp.out','interp.err','native.out','native.err'])
    out['cases'][tag]=dict(hashes(tag,rows),native=sha((p/(tag+'.native.elf')).read_bytes()),result=rc,call_sites=len(calls))
(p/'gate.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
