from pathlib import Path
import json
import sys
import wire_v2 as w

r,out=map(Path,sys.argv[1:])
p=Path(__file__).parent
ra=json.loads((r/'provenance.json').read_bytes())
rt=json.loads((p/'trusted-registry.json').read_bytes())
assert ra==rt
assert (r/'export-v2.rt').read_bytes()==(p/'export-v2.rt').read_bytes()
assert w.digest((p/'export-v2.rt').read_bytes())==rt['typed_exporter_source_sha256']
assert not (r/'original-main.txt').exists() and not (r/'original-record.txt').exists()
def source(v):
    z={k+'_packet':(r/f'{v}-{k}.jsonl').read_bytes() for k in ('app','producer','layout')}
    z.update({k+'_packed_mir':(r/f'{v}-{k}.mir').read_bytes() for k in ('app','records')})
    z['records_source']=(r/('records.rt' if v=='original' else 'records-mutant.rt')).read_bytes()
    z['app_source']=(r/'app.rt').read_bytes()
    z['native_status']=(r/f'native-{v}.status').read_bytes()
    z['interpreter_status']=(r/f'interpreter-{v}-result.txt').read_bytes()
    return z
original,mutant=source('original'),source('mutant')
for same in ('app_packet','layout_packet','app_packed_mir','app_source'):
    assert original[same]==mutant[same]
old=b'{"type":"u8","bits":4}'
assert original['producer_packet'].count(old)==1
assert original['producer_packet'].replace(old,old.replace(b'4}',b'5}'))==mutant['producer_packet']
for v,s,n in [('original',original,0),('mutant',mutant,1)]:
    assert int(s['native_status'])==n and s['interpreter_status'].strip()==f'returned {n}'.encode()
    code,ev=w.admit_and_lower(rt,v,s)
    assert (ev['size'],ev['align'])==(5,1)
    assert ev['app']['stmt_direct_call']==1 and ev['app']['element']==1
    assert ev['producer']['construct']==1
    for k,x in code.items():(out/f'{v}-{k}').write_text(x)
    (out/f'{v}-admission.json').write_text(json.dumps(ev,indent=2)+'\n')
evil=[]
a,b,c=[original[k] for k in ('app_packet','producer_packet','layout_packet')]
evil.append(('unknown-callee','app_packet',a.replace(b'"callee":"9050541498867708228"',b'"callee":"9050541498867708229"')))
evil.append(('generic-call','app_packet',a.replace(b'"generic_args":[]',b'"generic_args":[1]')))
evil.append(('arity-mismatch','app_packet',a.replace(b'"args":[],"generic_args":[]',b'"args":[{"copy":1}],"generic_args":[]')))
evil.append(('nonclosed-producer-id','producer_packet',b.replace(b'"item_id":"9050541498867708228"',b'"item_id":"9050541498867708229"')))
evil.append(('record-identity','layout_packet',c.replace(b'"item_id":"16799952813525644004"',b'"item_id":"16799952813525644005"')))
evil.append(('bad-field','app_packet',a.replace(b'{"field":3}',b'{"field":5}',1)))
evil.append(('width-in-layout','layout_packet',c.replace(b'{"field":"u8"}',b'{"field":"u32"}',1)))
evil.append(('unsupported-layout','layout_packet',c.replace(b'"align_request":1',b'"align_request":8')))
evil.append(('wrong-ISA','app_packet',a.replace(b'wasm32-wasi-preview1',b'rv64-linux-lp64d')))
evil.append(('missing-footer','app_packet',b'\n'.join(a.splitlines()[:-1])+b'\n'))
results={}
for name,key,value in evil:
    assert value!=original[key]
    mix={**original,key:value}
    try:w.close(mix)
    except w.Refused as e:results[name]=str(e)
    else:raise AssertionError('unadmitted v2 structure '+name)
# All sealed receipt fields independently reject a mismatched payload. Swapping
# in the genuine, well-typed source mutant must still fail the original binding.
for k in original:
    altered={**original,k:original[k]+b'!'}
    try:w.admit_and_lower(rt,'original',altered)
    except w.Refused as e:
        assert 'integrity mismatch' in str(e)
        results['integrity-'+k]=str(e)
    else:raise AssertionError('untrusted payload accepted '+k)
try:w.admit_and_lower(rt,'original',{**original,'producer_packet':mutant['producer_packet']})
except w.Refused as e:results['authentic-but-wrong-producer']=str(e)
else:raise AssertionError('cross-variant provenance accepted')
try:w.ww.decode(original['app_packet'])
except w.Refused as e:results['v1-still-rejects-v2']=str(e)
else:raise AssertionError('v1 implicitly admitted v2')
assert len(results)==21
(out/'admission-controls.json').write_text(json.dumps(results,indent=2)+'\n')
# Negative codegen-only trap probe, not an upstream vulnerability test.
new=a.replace(b'{"element":{"copy":20}}',b'{"element":{"const":{"type":"uword","bits":5}}}')
assert new!=a
code,_=w.close({**original,'app_packet':new})
(out/'oob-app.c').write_text(code['app.c'])
print(json.dumps(results))
