from pathlib import Path
import json,sys,hashlib
p=Path(sys.argv[1]);sha=lambda b:hashlib.sha256(b).hexdigest()
def packet(tag):
 rows=[json.loads(l) for l in (p/(tag+'.jsonl')).read_bytes().splitlines()]
 assert (p/(tag+'.status')).read_bytes()==b'0\n' and not (p/(tag+'.stderr')).read_bytes() and not (p/(tag+'.debug.stderr')).read_bytes()
 assert rows[0]['kind']=='source-only' and rows[0]['target_authorized'] is False and rows[0]['terms']==0 and rows[-1]['complete']>0
 return rows
def hashes(tag,rows):return {'source':sha((p/(tag+'.rt')).read_bytes()),'mir':sha((p/(tag+'.mir')).read_bytes()),'typed':sha((p/(tag+'.jsonl')).read_bytes()),'header':rows[0],'rows':len(rows),'statements':rows[-1]['complete']}
h=packet('helper');assert h[0]['name']=='signedlib::mix' and h[0]['result']=='i16' and h[1:3]==[{'formal':'i8'},{'formal':'i16'}]
assert not any(r.get('op')=='direct_call' for r in h)
assert {r['value']['op'] for r in h if r.get('op')=='assign'} >= {'cast','mul_strict','sub_strict','lt'}
assert any(r['value'].get('from')=='i16' and r['value'].get('to')=='i8' for r in h if r.get('op')=='assign')
ident=h[0]['item'];s=(p/'driver.rt').read_bytes();o={'helper':hashes('helper',h),'cases':{}}
for tag,expected in [('exact',42),('swapped',4),('wrong_high',5),('narrow_pos','LossyCast'),('narrow_neg','LossyCast'),('overflow_pos','Overflow'),('overflow_neg','Overflow')]:
 rows=packet(tag);assert rows[0]['name']=='listall::main' and rows[0]['result']=='u8'
 calls=[r for r in rows if r.get('op')=='direct_call'];assert len(calls)==(5 if type(expected)is int else 1)
 assert all(r['callee']==ident and r['generic_args']==[] and len(r['args'])==2 for r in calls)
 if tag=='exact':want=s
 elif tag=='swapped':want=s.replace(b'signedlib::mix(a as i8, b)',b'signedlib::mix(b as i8, a)',1)
 elif tag=='wrong_high':want=s.replace(b'!= -1997i16',b'!= -1996i16',1)
 else:
  a,b={'narrow_pos':(0,128),'narrow_neg':(0,-129),'overflow_pos':(1,16384),'overflow_neg':(1,-10923)}[tag]
  want=f'fn main() -> u8 {{ let v = signedlib::mix({a}i8, {b}i16); if v == 0i16 {{ 41 }} else {{ 43 }} }}\n'.encode()
 assert want==(p/(tag+'.rt')).read_bytes()
 elf=(p/(tag+'.native.elf')).read_bytes();assert elf[18:20]==b'\x3e\x00'
 rc=int((p/(tag+'.native.status')).read_text())
 status_full=(p/(tag+'.interp.status')).read_text().splitlines()
 assert status_full;status=status_full[0]
 if type(expected)is int:
  assert rc==expected and status==f'returned {expected}'
  assert not (p/(tag+'.native.out')).read_bytes() and not (p/(tag+'.native.err')).read_bytes()
 else:
  assert status==f'faulted: {expected}'
  assert len(status_full)==3 and 'in signedlib::mix at [' in status_full[1] and 'in listall::main at [' in status_full[2]
  # Record the observed unproved native return, never treat it as fault equivalence.
  assert rc==43 and not (p/(tag+'.native.out')).read_bytes() and not (p/(tag+'.native.err')).read_bytes()
 # Keep actual native behavior independent; do not label it a Wasm/interpreter trap.
 o['cases'][tag]=dict(hashes(tag,rows),native=sha(elf),native_exit=rc,official_interpreter=status,native_returned_in_fault_case=(type(expected)is not int and rc in (41,43)),native_fault_equivalence=('FAIL_NATIVE_RETURNED_WHILE_INTERPRETER_FAULTED' if type(expected)is not int else 'not_applicable'),official_stack=status_full[1:],call_sites=len(calls))
o['source_witness_verified']=True;o['native_fault_equivalence']='FAIL'
print(json.dumps(o,indent=2));(p/'gate.json').write_text(json.dumps(o,indent=2)+'\n')
