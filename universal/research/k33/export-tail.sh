phase=original-typed-packets
python3 - "$RUNNER_TEMP/k31-verified.zip" "$stage" <<'PY'
import sys, pathlib, zipfile, hashlib
f,d=map(pathlib.Path,sys.argv[1:])
assert hashlib.sha256(f.read_bytes()).hexdigest()=='c78f6a31a163bea292e6c1d7c3c4a5da861ee7d054457096e525af4519558999'
with zipfile.ZipFile(f) as z:
 for k in ('variants','mismatch-callee','mismatch-caller'):
  (d/(k+'.mir')).write_bytes(z.read(k+'.mir'))
PY
for f in variants mismatch-callee mismatch-caller; do
 for symbol in lent change; do
  output="$receipt/$f-$symbol"
  if ! $RUN_UNDER "$stage/wasmreader" source-facts-only "$stage/$f.mir" "variants::$symbol" > "$output.part" 2>"$output.stderr"; then cat "$output.part" "$output.stderr"; exit 1; fi
  test ! -s "$output.stderr"
  mv "$output.part" "$output.jsonl"
  cat "$output.jsonl"
 done
done
python3 - "$receipt" "$stage" <<'PY'
import json,hashlib,pathlib,sys
r,d=map(pathlib.Path,sys.argv[1:])
def load(pre,s):
 a=[json.loads(l) for l in (r/f'{pre}-{s}.jsonl').read_text().splitlines()]
 assert a[0]['target_authorized'] is False and a[0]['name']=='variants::'+s
 assert a[-1]['complete']>0
 return a
cases={f:{s:load(f,s) for s in ('lent','change')} for f in ('variants','mismatch-callee','mismatch-caller')}
a,b,c=(cases[n] for n in ('variants','mismatch-callee','mismatch-caller'))
assert a['lent']==b['lent'] and a['change']==c['change']
def calls(rows): return [x for x in rows if x.get('op')=='direct_call']
def payload(rows):
 cs=[x for x in rows if x.get('op')=='assign' and x['value']['op']=='construct' and x['value']['variant']==1]
 assert len(cs)==1; args=cs[0]['value']['args']; assert len(args)==1 and args[0]['const']['type']=='u8'
 return args[0]['const']['bits']
assert len(calls(a['lent']))==1 and len(calls(c['lent']))==2
assert calls(a['lent'])[0]['args']==[{'copy':3}] and calls(a['lent'])[0]['dst']==4
assert payload(a['change'])==1 and payload(b['change'])==2
result={'kind':'compiler-packed-function-inventory','inputs':{n:hashlib.sha256((d/(n+'.mir')).read_bytes()).hexdigest() for n in cases},
'original_arguments':calls(a['lent'])[0],'original_payload':1,'altered_payload':2,'recompiled_two_call_count':2,'target_authorized':False}
(r/'summary.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
PY
phase=complete
