"""Replay the archived K36 differential and original native receipt without downloads."""
import base64
import hashlib
import io
import json
from pathlib import Path
import subprocess
import tempfile
from zipfile import ZipFile

R = Path(__file__).resolve().parent
E = R / "evidence"

def check(condition, rationale):
    if not condition:
        raise ValueError(rationale)

def open_receipt(entry):
    raw = base64.b64decode((E / entry["file"]).read_bytes())
    check(len(raw) == entry["bytes"], "archive size mismatch")
    check("sha256:"+hashlib.sha256(raw).hexdigest() == entry["sha256"], "archive checksum mismatch")
    zz = ZipFile(io.BytesIO(raw))
    check(zz.testzip() is None, "incomplete archive")
    return zz

def main():
    manifest = json.loads((E / "receipts.json").read_bytes())
    with open_receipt(manifest["native"]) as native:
        check(native.read("summary.tsv") == b"exact\t27\treturned 27\nwrong\t2\treturned 2\n", "wrong native/interpreter test outcomes")
        changed_inputs = [native.read("variants.rt"), native.read("variants.mir")]
    results = []
    for entry in manifest["wasm"]:
        with open_receipt(entry) as w:
            check(w.read("host.txt").decode().strip() == entry["host"], "host mismatch")
            check([w.read("changed.rt"), w.read("changed.mir")] == changed_inputs, "Wasm/native source or packed-MIR mismatch")
            control=json.loads(w.read("refusals.json"))
            check(len(control)==2 and control["genuine_two_call_caller"]=="unproved changed caller", "refusal missing")
            with tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)
                b=[]
                for fixture,key in (("original","baseline"),("changed","control")):
                    f=fixture+".wasm"
                    data=w.read(f)
                    check(len(data)==355 and hashlib.sha256(data).hexdigest()==entry[key],"different generated command")
                    b.append(data)
                    (p/f).write_bytes(data)
                check([(x,y) for x,y in zip(*b) if x!=y] == [(1,2)], "expected data-only binary distinction absent")
                subprocess.run(["node",str(R/"run.cjs"),tmp],check=True,timeout=20)
                raw=(p/"wasm-outputs.json").read_bytes()
                check(raw==w.read("wasm-outputs.json"),"different replay observations")
                results.append(raw)
    check(len(results)==2 and results[0]==results[1],"x64 and arm64 outputs differ")
    print("K36: both archived hosted Wasm results, pinned real source+MIR, fresh native and official interpreter agree.")

if __name__ == "__main__":
    main()
