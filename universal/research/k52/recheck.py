"""Witness gate replay only: never rerun or rewrite original compiler/native source objects."""
from pathlib import Path
import hashlib,zipfile,sys,subprocess,tempfile,json
here=Path(__file__).resolve().parent;out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
p=here/'evidence/native-original.zip';b=p.read_bytes();sha=lambda x:hashlib.sha256(x).hexdigest()
assert sha(b)=='49f11b4dbce144c2317a6ab577514b06bd6a066d169bc72a77594698a60b92bb' and len(b)==82700
with tempfile.TemporaryDirectory(prefix='k52-original-') as td:
 root=Path(td);z=zipfile.ZipFile(p);assert z.testzip() is None and len(z.namelist())==len(set(z.namelist()))==116
 assert z.read('terminal.tsv')==b'validate-scalar-function-and-call-identity\t1\n'
 for fn in z.namelist():
  assert Path(fn).name==fn and fn not in ('.','..')
  (root/fn).write_bytes(z.read(fn))
 for fn in ('helper.rt','driver.rt','reader.rt'):
  source='read.rt' if fn=='reader.rt' else fn;assert (root/fn).read_bytes()==(here/source).read_bytes()
 (out/'original-member-manifest.sha256').write_text(''.join(f'{sha(z.read(n))}  {n}\n' for n in sorted(z.namelist())))
 (out/'original-terminal.tsv').write_bytes(z.read('terminal.tsv'))
 r=subprocess.run([sys.executable,str(here/'gate_geometry.py'),str(root)],capture_output=True,timeout=25)
 (out/'gate.stdout').write_bytes(r.stdout);(out/'gate.stderr').write_bytes(r.stderr)
 assert r.returncode==0 and not r.stderr
 g=(root/'gate.json').read_bytes();(out/'verified-gate.json').write_bytes(g)
 a=json.loads(g);assert a['source_witness_verified'] is True and a['cases']['overflow']['native_fault_equivalence']=='FAIL_NATIVE_RETURNED_WHILE_INTERPRETER_FAULTED'
 receipt={'input_zip_sha256':sha(b),'original_terminal':'failed direct-projection gate','original_files':len(z.namelist()),'exact_geometry_verified':True,'source_witness_verified':True,'native_fault_equivalence':'FAIL','recompiled':False}
 (out/'receipt.json').write_text(json.dumps(receipt,indent=2)+'\n')
 print(json.dumps(receipt))
