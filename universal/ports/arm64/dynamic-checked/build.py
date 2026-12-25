"""Regenerate one runtime-input-independent body from the original approved typed packet.
No vector, observed value or expected panic text is used as a compiler codegen input.
"""
import hashlib,importlib.util,json,stat,sys,zipfile
from pathlib import Path,PurePosixPath
ROOT=Path(__file__).resolve().parents[4]
DYN=ROOT/"universal/evidence/rv64-dynamic-arithmetic-20261226"
OLD=ROOT/"universal/evidence/rv64-native-panic-20261225"
DYN_SHA="086ebce2f71e5cbb9a8db2c0f9017db271c74e78bd6c8c7f30075487e5013bbf"
OLD_SHA="42c719b7b3aadad63e4be3459800770c23af4edd1088a6942f11fdcb7611594a"
SRC=DYN/"source/rv64-width-dynamic"
sys.path.insert(0,str(OLD/"source/rv64-width-panic"))
sys.path.insert(0,str(SRC))
import emit,lower_core,verify_oracles
def h(x):return hashlib.sha256(x).hexdigest()
def need(ok,why):
    if not ok:raise ValueError(why)
def auth(path,size,digest,count,manifest,prefix):
    b=path.read_bytes();need((len(b),h(b))==(size,digest),"wrong immutable archive")
    z=zipfile.ZipFile(path);names=z.namelist()
    need(len(names)==len(set(names))==count and z.testzip() is None,"corrupted archive")
    for i in z.infolist():
        p=PurePosixPath(i.filename)
        need(not p.is_absolute() and ".." not in p.parts and not stat.S_ISLNK(i.external_attr>>16),"unsafe archive member")
    rows={}
    for line in z.read(manifest).decode().splitlines():
        sha,n=line.split("  ",1)
        need(n.startswith(prefix),"manifest path prefix")
        n=n[len(prefix):]
        need(n not in rows and h(z.read(n))==sha,"manifest mismatch "+n);rows[n]=sha
    need(set(names)==set(rows)|{manifest},"unmanifested archive member")
    return z
def main(stage):
    stage.mkdir(exist_ok=False,parents=True)
    original=auth(OLD/"cross-exact.zip",288148,OLD_SHA,146,"input.sha256","")
    prior=auth(DYN/"dynamic-cross.zip",698416,DYN_SHA,302,"manifest","./")
    names=["original-add_lanes.jsonl","original-file.jsonl","original.rt","original.mir","panicking-link.rt","process.rt","panicking.rt","core-panic-typed.txt","core-mir.sha256"]
    for k in ("original","mutant","overflow","relocated"):
        names.extend([k+"-native.status",k+"-native-x64.elf","checks/x64/"+k+".stderr","checks/x64/"+k+".stdout",k+("-interpreter.status" if k in ("original","mutant") else "-interpreter-result.txt")])
    for n in names:
        data=original.read(n);need(data==prior.read(n),"prior source input differs "+n)
        p=stage/n;p.parent.mkdir(exist_ok=True,parents=True);p.write_bytes(data)
    # Only fixed source typed packet and static source location enter emitter.
    verify_oracles.valid_typed_panic_core(stage)
    (stage/"leaf.c").write_text(emit.lower((stage/"original-add_lanes.jsonl").read_bytes(),(stage/"original-file.jsonl").read_bytes()))
    lower_core.make(stage,stage/"core.c")
    # Compare against prior source output *after* regenerating independently
    # from admitted typed packets, and then copy prior results as test oracle.
    for n in ("leaf.c","core.c"):
        need((stage/n).read_bytes()==prior.read(n),"regenerated source differs "+n)
    (stage/"prior-host-results.json").write_bytes(prior.read("results-host.json"))
    (stage/"driver.c").write_text((SRC/"driver.c").read_text().replace("#if !defined(__riscv)","#if !defined(__riscv) && !defined(__aarch64__)"))
    for n in ("emit.py","test.py"):
        (stage/("prior-"+n)).write_bytes((SRC/n).read_bytes())
    (stage/"source-receipt.json").write_text(json.dumps({"source_archive":OLD_SHA,"prior_dynamic_archive":DYN_SHA,"immutable_original_files":len(names),"regenerated_leaf_sha256":h((stage/"leaf.c").read_bytes()),"regenerated_core_sha256":h((stage/"core.c").read_bytes()),"admission":"exact original checked-add function, no per-vector specialization"},indent=2)+"\n")
if __name__=="__main__":main(Path(sys.argv[1]))
