"""Compare digest-verified native Judge observation bundles (no checkout needed)."""
from pathlib import Path
import hashlib, json, re, sys, zipfile

def read(path):
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        if len(names)!=len(set(names)) or z.testzip() is not None:
            raise ValueError("ambiguous or corrupt ZIP")
        actual={p:hashlib.sha256(z.read(p)).hexdigest() for p in names if not p.endswith("/") and p!="SHA256SUMS"}
        manifest={}
        for line in z.read("SHA256SUMS").decode().splitlines():
            h,p=line.split("  ",1)
            if p in manifest or not re.fullmatch(r"[a-f0-9]{64}",h):
                raise ValueError("invalid manifest")
            manifest[p]=h
        if actual!=manifest: raise ValueError("manifest does not cover and match all archive members")
        return {p:z.read(p) for p in sorted(actual)}

def comparison(ll, ww):
    l,w=(json.loads(d["summary.json"]) for d in (ll,ww))
    if l["revision"]!=w["revision"] or l["assertions_sha256"]!=w["assertions_sha256"]:
        raise ValueError("different commits or expectations")
    if set(l["cases"])!=set(w["cases"]): raise ValueError("different case sets")
    ret={"revision":l["revision"],"assertions_sha256":l["assertions_sha256"],
         "baseline_linux":l["baseline_exit"],"baseline_windows":w["baseline_exit"],"cases":[]}
    for k,case in enumerate(l["cases"]):
        prefix=f"case-{k}/"
        a,b=(set(n for n in d if n.startswith(prefix) and n.endswith(".in")) for d in (ll,ww))
        common=sorted(a&b)
        different_inputs=[n for n in common if ll[n]!=ww[n]]
        mismatches=[]
        for n in common:
            out=n[:-3]+".out"
            if ll[out] and ww[out] and ll[out][0]!=ww[out][0]:
                mismatches.append({"frame":n,"linux_verdict":ll[out][0],"windows_verdict":ww[out][0],
                    "windows_limit_code":ww[out][1] if ww[out][0]==3 and len(ww[out])>1 else None})
        src={n for n in ll if n in ww and n.startswith(prefix) and n.endswith(".antt")}
        ret["cases"].append({"test":case,"linux_exit":l["cases"][case]["exit"],"windows_exit":w["cases"][case]["exit"],
              "linux_frames":len(a),"windows_frames":len(b),"common_frames":len(common),
              "nonidentical_inputs":different_inputs,"same_common_sources":all(ll[n]==ww[n] for n in src),
              "common_verdict_differences":mismatches})
    return ret

if __name__=="__main__":
    l,w=map(read,map(Path,sys.argv[1:3]))
    print(json.dumps(comparison(l,w),indent=2))
