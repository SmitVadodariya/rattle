"""Paired cold-cache timing and real import/declaration equivalence; Linux only on a disposable checkout."""
from __future__ import annotations
from pathlib import Path
import hashlib, json, os, re, statistics, subprocess, sys
root = Path.cwd()
temp = Path(os.environ["RUNNER_TEMP"]) / "rattle-con-bench"
temp.mkdir()
exe = (root / "antt/target/release/antt").resolve()
encoded = root / "antt/mathlib/third_party/mathlib/src/Names/__antt_win__.Con.antt"
legacy = root / "antt/mathlib/third_party/mathlib/src/Names/Con.antt"
def digest_blob(path):
    data=path.read_bytes()
    return hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
assert digest_blob(root/"antt/mathlib/third_party/mathlib/src/Names.antt")=="8dccf2dfe5ca7b44da27db8a589aaa7f01576c60"
assert digest_blob(encoded)=="decbbdc297cf43fa4b9ae85b0c9f3ff61d446163" and not legacy.exists()
results=[]
try:
    for ix,mode in enumerate(["legacy","encoded","encoded","legacy"]):
        other,chosen=(encoded,legacy) if mode=="legacy" else (legacy,encoded)
        if other.exists():
            assert not chosen.exists() and digest_blob(other)=="decbbdc297cf43fa4b9ae85b0c9f3ff61d446163"
            other.rename(chosen)
        assert not other.exists() and digest_blob(chosen)=="decbbdc297cf43fa4b9ae85b0c9f3ff61d446163"
        folder=temp/f"{ix}-{mode}"
        test=subprocess.run([sys.executable,"-u","universal/tools/probe-real-names.py",str(root),str(folder),str(exe)],text=True,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
        (temp/f"{ix}-{mode}.log").write_text(test.stdout)
        print(test.stdout,flush=True)
        if test.returncode: raise SystemExit(f"Real {mode} consumer failed: {test.returncode}")
        metrics=re.search(r"positive elapsed seconds: ([\d.]+) child peak RSS KiB: (\d+)",test.stdout)
        assert metrics
        terms={}
        for term in ["Con","comap","unwrap"]:
            cmd=subprocess.run(["timeout","240",str(exe),"print","src/Client.antt",term],cwd=folder,env=dict(os.environ,ANTT_CACHE_DIR=str(folder/"cache")),stdout=subprocess.PIPE,stderr=subprocess.PIPE)
            (temp/f"{ix}-{mode}-{term}.log").write_bytes(cmd.stdout+cmd.stderr)
            if cmd.returncode or not cmd.stdout.strip():
                raise SystemExit(f"Could not print declaration of {term} ({mode}): {(cmd.stdout+cmd.stderr)[-1100:]}")
            terms[term]=hashlib.sha256(cmd.stdout).hexdigest()
        if results: assert terms==results[0]["declaration_sha256"], "Real declarations differ between representations"
        results.append(dict(mode=mode,seconds=float(metrics[1]),peak_rss_kib=int(metrics[2]),declaration_sha256=terms))
        (temp/"report.json").write_text(json.dumps(results,indent=2)+"\n")
finally:
    if legacy.exists() and not encoded.exists() and digest_blob(legacy)=="decbbdc297cf43fa4b9ae85b0c9f3ff61d446163":
        legacy.rename(encoded)
def median(mode,key):return statistics.median(r[key] for r in results if r["mode"]==mode)
times=median("encoded","seconds")/median("legacy","seconds")
rss=median("encoded","peak_rss_kib")/median("legacy","peak_rss_kib")
print(f"encoded / legacy median cold ratios: time={times:.3f} RSS={rss:.3f}")
assert times <= 1.5 and rss <= 1.25, "Predeclared performance guard failed; do not recommend adoption."
