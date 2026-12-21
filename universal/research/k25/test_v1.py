from pathlib import Path
import json
import sys
from wire_v1 import admit_and_lower,decode,lower_checked,Refused

root,out=map(Path,sys.argv[1:])
# This registry is independently pinned in the branch, not inferred from
# the transport receipt or from the packet under test.
trust=Path(__file__).parent/'trusted-registry.json'
assert trust.read_bytes()==(root/'provenance.json').read_bytes()
registry=json.loads(trust.read_text())
loaded={}
for v,expected in [('original',7),('mutant',221)]:
 src='operations.rt' if v=='original' else 'operations-mutant.rt'
 cs=[(root/x).read_bytes() for x in [
     f'{v}.jsonl',f'{v}.mir',src,f'native-{v}.status',f'interpreter-{v}-result.txt']]
 assert int(cs[3])==expected
 assert cs[4].strip()==b'returned '+str(expected).encode()
 generated,receipt=admit_and_lower(registry,v,*cs)
 assert receipt['selector']=='operations::main' and receipt['events']==13
 (out/(v+'.c')).write_text(generated)
 (out/(v+'-admission.json')).write_text(json.dumps(receipt,indent=2)+'\n')
 loaded[v]=cs
raw=loaded['original'][0]
tests={
 'future-version': raw.replace(b'"version":1',b'"version":2',1),
 'target-mismatch':raw.replace(b'"pointer_bits":32',b'"pointer_bits":64',1),
 'duplicate-key':raw.replace(b'"version":1',b'"version":1,"version":1',1),
 'truncated-missing-trailer':b'\n'.join(raw.splitlines()[:-1])+b'\n',
 'unknown-operation':raw.replace(b'"op":"load"',b'"op":"arbitrary_address_load"',1),
 'forged-numeric-address':raw.replace(b'"op":"with_addr","args":[{"copy":6},{"copy":3}]',
                                      b'"op":"with_addr","args":[{"copy":6},{"const":{"type":"uword","bits":1024}}]',1),
 'wrong-store-width':raw.replace(b'"type":"u8","bits":7',b'"type":"u32","bits":7',1),
 'nontyped-integer':raw.replace(b'"type":"u8","bits":7',b'"type":"u8","bits":true',1),
}
results={}
for n,src in tests.items():
 assert src!=raw
 try: lower_checked(decode(src))
 except Refused as e:results[n]=str(e)
 else:raise AssertionError('unadmitted machine packet accepted '+n)
cs=loaded['original']
for i,n in enumerate(['packet','packed_input','rattle_source','native_status','interpreter_status']):
 bad=cs.copy();bad[i]+=b'INVALID'
 try:admit_and_lower(registry,'original',*bad)
 except Refused as e:
  assert 'integrity mismatch' in str(e)
  results['integrity-'+n]=str(e)
 else:raise AssertionError('wrong receipt accepted '+n)
for field,value in [('target','x86_64-linux'),('compiler_sha256','0'*64),('upstream','0'*40)]:
 falso={**registry,field:value}
 try:admit_and_lower(falso,'original',*cs)
 except Refused as e:results['registry-'+field]=str(e)
 else:raise AssertionError('wrong producer accepted '+field)
assert len(results)==16  # eight structural + five content digests + three producer controls
(out/'admission-controls.json').write_text(json.dumps(results,indent=2)+'\n')
print(json.dumps(results))
