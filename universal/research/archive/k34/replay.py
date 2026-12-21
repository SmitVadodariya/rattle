"""Offline K34 check. Downloads not required after the three recorded CI ZIPs are archived."""
from pathlib import Path
from zipfile import ZipFile
import io,base64,hashlib,json,sys,subprocess
def verify(blobs,pins):
 def demand(c,m):
  if not c: raise ValueError(m)
 for key,b in blobs.items():
  demand(hashlib.sha256(b).hexdigest()==pins[key],key+' zip digest')
 zs={k:ZipFile(io.BytesIO(v)) for k,v in blobs.items()}
 for z in zs.values():demand(z.testzip() is None,'ZIP integrity')
 oracle=zs['oracle'];demand(oracle.read('summary.tsv').decode().splitlines()==['exact\t27\treturned 27','wrong\t2\treturned 2'],'real baseline + discriminating negative')
 demand(oracle.read('terminal.tsv')==b'complete\t0\n','unfinished native run')
 for n in ('exact','wrong'):
  for m in ('native','interp'):
   for ext in ('out','err'):demand(not oracle.read(f'{n}.{m}.{ext}'),f'{n} {m} {ext}')
 x,a=zs['x64'],zs['arm64']
 for name in ('lent.wasm','lent.wat','results.json','calls.json','disassembly.txt'):
  demand(x.read(name)==a.read(name),name+' host mismatch')
 demand(x.read('host.txt').decode().strip()=='Linux x86_64' and a.read('host.txt').decode().strip()=='Linux aarch64','runner identity')
 demand(json.loads(x.read('results.json'))==[[v,2] for v in range(257)],'unexpected data')
 tree=json.loads(x.read('calls.json'));demand([p[1] for p in tree['lent']]==['store_option','change','load_option'] and [p[1] for p in tree['change']]==['store_option'],'target static calls')
 node='''const assert=require("node:assert/strict"); const m=new WebAssembly.Module(Buffer.from(process.argv[1],"base64"));assert.deepEqual(WebAssembly.Module.imports(m),[]); assert.deepEqual(WebAssembly.Module.exports(m),[{name:"lent",kind:"function"}]); const l=new WebAssembly.Instance(m).exports.lent;for(let i=256;i>=0;i--){assert.equal(l(i),2);assert.equal(l(0),2)}'''
 subprocess.run(['node','-e',node,base64.b64encode(x.read('lent.wasm')).decode()],check=True)
 print('PASS: original native x64 and official interpreter accepted 257 inputs, both distinguished the wrong test expectation; both hosted Wasm engines and this local Node replay matched. Target bytes:',len(x.read('lent.wasm')),hashlib.sha256(x.read('lent.wasm')).hexdigest())
if __name__=='__main__':
 root=Path(__file__).resolve().parent
 pins=json.loads((root/'digests.json').read_text())
 verify({k:base64.b64decode((root/(k+'.zip.b64')).read_bytes()) for k in pins},pins)
