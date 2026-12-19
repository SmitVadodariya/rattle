"""Validate proof transcripts, the repeated scalar check and the RV64 replay ZIP."""
from pathlib import Path
import hashlib
import json
import re
import runpy
import zipfile

here = Path(__file__).resolve().parent
sha = lambda x: hashlib.sha256(x).hexdigest()


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(filename, pin):
    path = here / filename
    require(sha(path.read_bytes())==pin, filename)
    with zipfile.ZipFile(path) as z:
        require(len(z.namelist())==len(set(z.namelist())), "duplicates")
        return {name:z.read(name) for name in z.namelist()}


def proof(run, revision, pin, n):
    data = read(f"scalar-proof-{run}-1.zip",pin)
    source = (here.parent/"proofs/scalar/src/Lib.antt").read_bytes()
    names = re.findall(r"^pub (\w+) :",source.decode(),re.M)
    require(len(set(names))==len(names)==21,"source inventory")
    require(data["input.txt"].splitlines()[0].decode()==revision,"proof revision")
    if n == 21:
        require((sha(source)+"  universal/proofs/scalar/src/Lib.antt").encode() in data["input.txt"].splitlines(),"proof source")
    require(f"{n} declaration(s) admitted, 0 rejected, 0 with holes".encode() in data["check.txt"],"elaboration")
    require(b"TypeMismatch" in data["negative.txt"] and b"1 rejected" in data["negative.txt"],"control")
    for name in names[:n]:
        lines = data["core.txt" if name=="scalar32" else name+".txt"].decode().splitlines()
        require(lines.count("kernel: new")==lines.count("kernel: proved")==1,name)
        require(lines[-1]=="passed" and lines[-2].endswith("axioms: none"), name)
        require(lines[-3].startswith('"scalarproof.'+name+'" :'),name)
    print(run, n, "statements checked by both kernels with no reported axioms")


def rv():
    data = read("rv64-emulated-50505524701-1.zip","37b8b49b478d62219aa236f420abf85a66014bf1c2de6fa5eb8d1efaa77ce552")
    sums = data.pop("SHA256SUMS").decode().splitlines()
    require(sorted(sums)==sorted(sha(b)+"  "+k for k,b in data.items()),"RV checksums")
    record = json.loads(data["record.json"])
    script = here.parent/"rv64/replay.py"
    require(data["replay.py"]==script.read_bytes(),"replay source")
    require(data["revision.txt"].decode().strip()=="c18a2c3cd55667723dc05a69c01f3f095440881d","revision")
    tool = runpy.run_path(str(script))
    require(record["mode"]=="qemu" and not record["hardware_attested"] and record["archive"]==tool["PIN"],"scope")
    require(sha(data["033-1.bin"])=="f154287a13520fba159386ee9c3650100446cde842267e7e70c7588d5a07bf24","033")
    for bits in (128,256,512,1024):
        require(sha(data[f"036-{bits}.bin"])=="63baf04a05616781c63e21063a6611304ccde5e4db8127ea1f15fbe0f07f1094","036")
    all_states = {"0,0","0,1","1,0","1,1"}
    model = dict(W0R0=all_states,W0R1=all_states,W1R0=all_states,W1R1=all_states-{"1,0"})
    for trial in range(1,6):
        tool["check_trial"](data[f"035-{trial}.txt"],model)
    require(len(record["outputs"])==10 and all(sha(data[k])==v for k,v in record["outputs"].items()),"outputs")
    print("RV64 emulation confirmed for atomic fixture, five trials and four vector lengths")


if __name__=="__main__":
    proof(50504804742,"31a85cc438323aaee4fa1a0ffbcc1584bc6e358d","6edce7430fe35f131f1c5c18dc281618b776fac3e97a480ebaf5428ddd0d8489",13)
    proof(50505308429,"9a0817a48c7b2f7fa8a80ea26c50391a4a07bc10","b5db69adb8d1d61aa3dcc23b215178d2894022f6f35fe6384ff10fe2fb444a94",21)
    proof(50505860767,"c559a3bb725065805b52ce86fccccc6b0b4343d3","691f543607fe22d48ae90655e8aff4a73d74cba411316701484e4adb0ceda0de",21)
    rv()
