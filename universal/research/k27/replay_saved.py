"""Replay the exact Git-archived input bundle without any Actions downloads."""
from pathlib import Path
from tempfile import TemporaryDirectory
import base64
import json
import re
import subprocess
import sys
import wire_v3 as w

base=Path(__file__).resolve().parent
receipt=json.loads((base/'evidence'/'replay-inputs.json').read_text(),object_pairs_hook=w.v1.dictionary)
w.keys(receipt,'schema encoding native_input_files verified_wasm_files')
assert receipt['schema']=='rattle.k27.replay-inputs.v1' and receipt['encoding']=='base64'
record=json.loads((base/'evidence'/'verified-runners.json').read_text())
assert record['x64']['cases']==record['arm']['cases']
ref=record['x64']['cases']
assert set(ref)=={'frugal-original','frugal-mutant','levels'}
assert len(receipt['native_input_files'])<=75 and len(receipt['verified_wasm_files'])==3

with TemporaryDirectory(prefix='rattle-k27-replay-') as tmp:
    root=Path(tmp)
    native=root/'native'; native.mkdir()
    out=root/'out'; out.mkdir()
    for name,b64 in receipt['native_input_files'].items():
        assert re.fullmatch(r'[a-z0-9][a-z0-9.-]{0,99}',name) and type(b64) is str and len(b64)<=700000
        (native/name).write_bytes(base64.b64decode(b64,validate=True))
    subprocess.run([sys.executable,str(base/'verify.py'),'test',str(native),str(out),
                    str(base/'trusted-closure.json')],check=True,timeout=20)
    for name,v in ref.items():
        blob=base64.b64decode(receipt['verified_wasm_files'][name+'.wasm'],validate=True)
        assert len(blob)==v['bytes'] and w.sha(blob)==v['binary_sha']
        p=root/(name+'.wasm'); p.write_bytes(blob)
        result=subprocess.run(['node','--no-warnings',str(base/'verify.mjs'),'--case',str(p)],
                              check=False,timeout=10,capture_output=True)
        assert result.returncode==v['status'] and result.stdout==result.stderr==b''
        print(f"{name}: exit {result.returncode}, {len(blob)} bytes, no output")
