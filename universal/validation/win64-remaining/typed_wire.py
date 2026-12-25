"""Real typed-source verdict/dependency equivalence on a disposable CI checkout.

This only observes requests and responses in common::answers. It never edits
kernel implementation or expected answers. Linux reruns native/default,
plain and always-lowered audit against the same source and immutable checkout.
"""
import hashlib
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
import capture

CLIENT = capture.SOURCE / "kernels/judge/tests/common/mod.rs"
TARGET = "kernels/judge/tests/common/mod.rs"
FLAGS = ["cargo", "test", "--release", "--locked", "-p", "antt-judge", "--test", "unary_nat_fold",
         "--", "--nocapture", "--test-threads=1"]
def install():
    capture.rewrite(capture.SOURCE, TARGET, "    let items = file.split(", '''
    static SESSION: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
    let root = std::path::PathBuf::from(std::env::var_os("RATTLE_EVIDENCE").expect("evidence root"));
    let dir = root.join(format!("session-{:03}", SESSION.fetch_add(1, std::sync::atomic::Ordering::Relaxed)));
    std::fs::create_dir(&dir).unwrap();
    std::fs::write(dir.join("input.core.antt"), file).unwrap();
    let mut ordinal = 0usize;
    let items = file.split(''')
    capture.rewrite(capture.SOURCE,TARGET,'''        assert!(
            door.exchange(&frame, 0, &mut answer),
            "{}",
            String::from_utf8_lossy(&answer)
        );''','''        std::fs::write(dir.join(format!("{ordinal:05}.in")), &frame).unwrap();
        let ok = door.exchange(&frame, 0, &mut answer);
        std::fs::write(dir.join(format!("{ordinal:05}.out")), &answer).unwrap();
        std::fs::write(dir.join(format!("{ordinal:05}.open")), if ok { "true" } else { "false" }).unwrap();
        ordinal += 1;
        assert!(ok, "{}", String::from_utf8_lossy(&answer));''')
def decode(raw):
    tag = raw[0]
    if tag not in (0, 1, 2):
        raise ValueError(f"unexpected response tag {tag}")
    pos = 2 + raw[1] if tag == 2 else 1
    head = raw[:pos]
    costs = []
    for _ in range(4):
        n, shift = 0, 0
        while True:
            b=raw[pos]; pos+=1
            n |= (b&127) << shift
            shift += 7
            if b<128: break
            if shift>=70: raise ValueError("oversized wire cost")
        costs.append(n)
    return head,costs,raw[pos:]
def files(root):
    return {p.relative_to(root) for p in root.glob("session-*/*") if p.suffix in (".antt",".in",".out",".open")}
def compare(a,b):
    aa,bb=files(a),files(b)
    frames=sorted(p for p in aa if p.suffix==".in")
    inventories_match=aa==bb and len({p.parent for p in frames})==3
    receipt={"source_requests_open_verdict_dependency_match":False,"frames":len(frames),"byte_identical":0,"cost_only_differences":[],"mismatches":[]}
    if not inventories_match or not frames:
        receipt["mismatches"].append("different or missing inventory")
        return receipt
    for rel in sorted(aa):
        x,y=(a/rel).read_bytes(),(b/rel).read_bytes()
        if rel.suffix!=".out":
            if x!=y: receipt["mismatches"].append(str(rel))
            if rel.suffix==".open" and (x!=b"true" or y!=b"true"):
                receipt["mismatches"].append(str(rel)+": closed door")
            continue
        hx,cx,dx=decode(x); hy,cy,dy=decode(y)
        if hx!=hy or dx!=dy:
            receipt["mismatches"].append({"frame":str(rel), "first_verdict":hx.hex(),"second_verdict":hy.hex(),
                                            "first_dependencies":dx.hex(),"second_dependencies":dy.hex()})
        elif x==y: receipt["byte_identical"]+=1
        else: receipt["cost_only_differences"].append({"frame":str(rel),"first":cx,"second":cy})
    receipt["source_requests_open_verdict_dependency_match"] = not receipt["mismatches"] and len(frames)==receipt["byte_identical"]+len(receipt["cost_only_differences"])
    return receipt
def main():
    out=Path(sys.argv[1]).resolve()
    out.mkdir(parents=True,exist_ok=False)
    receipt={"revision":subprocess.check_output(["git","rev-parse","HEAD"],cwd=capture.BASE,text=True).strip(),
             "host":platform.platform(),"profiles":{},"comparisons":{}}
    if subprocess.check_output(["git","status","--porcelain","--","antt/kernels/judge"],cwd=capture.BASE).strip():
        raise RuntimeError("dirty Judge")
    original=CLIENT.read_bytes()
    base_flags=os.environ.get("RUSTFLAGS","")
    oracle_modes={"normal":""}
    if platform.system()=="Linux": oracle_modes.update(plain="--cfg antt_plain_way",audit="--cfg antt_lower_at_once")
    success=True
    try:
        install()
        capture.command(["git","diff","--no-color","--","antt/kernels/judge/tests/common/mod.rs"],capture.BASE,out/"observation-only.patch")
        (out/"typed-assertions.rs").write_bytes((capture.SOURCE/"kernels/judge/tests/unary_nat_fold.rs").read_bytes())
        for mode,opt in oracle_modes.items():
            d=out/mode;d.mkdir()
            code=capture.command(FLAGS,capture.SOURCE,d/"test.log",{"RATTLE_EVIDENCE":str(d),"RUSTFLAGS":f"{base_flags} {opt}".strip()})
            log=(d/"test.log").read_text(encoding="utf-8",errors="replace")
            inp=sorted(d.glob("session-*/*.in"))
            complete=bool(inp) and len({p.parent for p in inp})==3 and all(p.with_suffix(".out").is_file() and p.with_suffix(".open").read_bytes()==b"true" for p in inp)
            valid=code==0 and complete and "3 passed; 0 failed; 0 ignored" in log
            receipt["profiles"][mode]={"exit":code,"frames":len(inp),"complete":complete,"all_three":valid}
            success &= valid
        for mode in oracle_modes:
            if mode=="normal": continue
            row=compare(out/"normal",out/mode)
            receipt["comparisons"][mode]=row
            success &= row["source_requests_open_verdict_dependency_match"]
    finally:
        CLIENT.write_bytes(original)
        (out/"summary.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
        files_out=sorted(p for p in out.rglob("*") if p.is_file() and p.name!="SHA256SUMS")
        (out/"SHA256SUMS").write_bytes("".join(f"{capture.digest(p)}  {p.relative_to(out).as_posix()}\n" for p in files_out).encode())
    print(json.dumps(receipt,indent=2),flush=True)
    return int(not success)
if __name__=="__main__": raise SystemExit(main())
