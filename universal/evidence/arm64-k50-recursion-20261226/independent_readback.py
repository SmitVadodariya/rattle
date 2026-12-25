"""K50 independent raw recursion and source-seal comparison."""
from pathlib import Path,PurePosixPath
from zipfile import ZipFile
from hashlib import sha256
from io import BytesIO
import json,sys,struct,stat
CASES=("exact","wrong_first","wrong_tail","overflow_max","overflow_inner")
VALID={"exact":61,"wrong_first":4,"wrong_tail":8};FAULT={"overflow_max":(41,1),"overflow_inner":(43,2)}
SYN=("same-rank","double-decrement","changed-bias","short-depth-cap")
def h(x):return sha256(x).hexdigest()
def archive(raw,dig,count,man,prefix="",extra=()):
    assert h(raw)==dig;z=ZipFile(BytesIO(raw));ns=z.namelist()
    assert z.testzip() is None and len(set(ns))==len(ns) and (count is None or len(ns)==count)
    assert all(not PurePosixPath(i.filename).is_absolute() and ".." not in PurePosixPath(i.filename).parts and not stat.S_ISLNK(i.external_attr>>16) for i in z.infolist())
    seen=set()
    for row in z.read(man).decode().splitlines():
        hh,n=row.split("  ",1);assert n.startswith(prefix);n=n[len(prefix):];assert n not in seen and h(z.read(n))==hh;seen.add(n)
    assert set(ns)==seen|{man,*extra};return z
def parse(raw):
    st=[];edges=bytearray();ent=se=re=depth=fd=t=x=0;faultvals=[];rets=[]
    for line in raw.decode().splitlines():
        if line.startswith("typed-fault "):assert line=="typed-fault Overflow recfold::sum@2.4 add_strict_u16";continue
        k,*a=line.split();u,v,w=[int(s,16) for s in a]
        if k=="I":
            assert w==len(st)+1<=256
            if st:assert st[-1]==(u+1,v)
            st.append((u,v));ent+=1;depth=max(depth,w)
        elif k in ("H","h"):
            assert st.pop()==(u,v) and (k=="h")==bool(st) and w==v+u*(u+1)//2 and w<=65535
            edges+=struct.pack("<HHHH",0 if k=="h" else 1,u,v,w);se+=k=="h";re+=k=="H"
        elif k=="D":assert st[-1]==(v,w) and u==len(st);fd=u
        elif k=="F":assert u==2 and w==0;faultvals.append(v)
        elif k=="T":t+=1
        elif k=="X":x+=1;assert v==1
        elif k=="R":assert not st;rets.append(u)
        else:assert k=="S"
    counts=dict(entries=ent,completed_self_edges=se,completed_root_edges=re,completed_edges=se+re,max_frames=depth,fault_depth=fd,loop_headers=t,structured_exits=x)
    return counts,bytes(edges),faultvals,rets,st
def read(a,b,c,d):
    arm=archive(Path(a).read_bytes(),"a000e3b07168c421bac99f200056ec5729f1f3717a80b61596debe5fa99a93db",None,"SHA256SUMS")
    host=archive(Path(b).read_bytes(),"f3dbe9568e3ef10c7b9386638bab6dca6c6c0b9757c89ce3ce29694d7995f17c",312,"SHA256SUMS")
    cross=archive(Path(c).read_bytes(),"4add8a7d6ab10ce6ec388f19a519cbbdb60eeb7236700f861ab56d3834d41364",177,"manifest","./")
    original=archive(cross.read("original-k50.zip"),"7d4b2154b8933a50c607b5be162cf546f2e97753178c9262b1bfc843102a6fca",137,"SHA256SUMS",extra=("terminal.tsv",))
    wasm=archive(Path(d).read_bytes(),"69ffad5e8cbadda4a8d18b8745a416c4e8ffd09f5b60b1254e5eba76c2a1b74d",42,"SHA256SUMS")
    assert original.read("terminal.tsv")==b"complete\t0\n"
    assert b"aarch64" in arm.read("host.txt") and b"x86_64" in host.read("host.txt")
    assert arm.read("revision.txt")==host.read("revision.txt")==b"ab72284880c188207f830e85ffb6d6ff58b9dd0a\n"
    inp=wt=0
    for k in ("helper",*CASES):
        suf=[".rt",".jsonl",".mir",".status",".stderr"]
        if k in CASES:suf+=[".native.elf",".native.status",".native.out",".native.err",".interp.status",".interp-process.status",".interp.out",".interp.err"]
        for s in suf:
            n=k+s;assert arm.read(n)==host.read(n)==cross.read(n)==original.read(n);inp+=1
            if s in (".rt",".jsonl",".mir"):assert original.read(n)==wasm.read(n);wt+=1
        assert original.read(k+".status")==b"0\n" and json.loads(original.read(k+".jsonl").splitlines()[0])["target_authorized"] is False
        assert arm.read(k+".c")==host.read(k+".c")==cross.read(k+".c")
    for n,s in (("original-gate.json","gate.json"),("source-reader.rt","reader.rt"),("original-manifest.txt","SHA256SUMS"),("original-terminal.tsv","terminal.tsv")):
        assert arm.read(n)==host.read(n)==cross.read(n)==original.read(s);inp+=1
    assert inp==74 and wt==18
    for n in ("build.py","run.py","aarch64-entry.S","probe.c","README.md"):assert arm.read(n)==host.read(n)
    for n in ("lower.py","build.py","validate.py","fault.c","trace.c","trace.h","x64-entry.S"):assert arm.read("generator/"+n)==host.read("generator/"+n)==cross.read("src/rv64-k50-recursion/"+n)
    ar=json.loads(arm.read("results.json"));hr=json.loads(host.read("results.json"));wr=json.loads(wasm.read("observations.json"));results={}
    assert sum(x["rejected_typed_mutations"] for x in json.loads(arm.read("refusals.json")).values())==56
    for k in (*CASES,*SYN):
        want=VALID.get(k,-4 if k in FAULT else -5)
        if k in CASES:
            assert host.read(k+".original-replay.status")==original.read(k+".native.status")
            if k in FAULT:assert int(host.read(k+".original-replay.status"))==FAULT[k][0]
            for s in ("stdout","stderr"):assert not host.read(k+".original-replay."+s)
        for j,obs in enumerate((True,) if k in SYN else (False,True)):
            n=k+("-observe" if obs else "")
            for z,ma,r in ((arm,183,ar[k]["results"][j]),(host,62,hr[k]["results"][j])):
                el=z.read(n+".elf");assert el[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",el,16)==(2,ma) and h(el)==r["sha256"] and len(el)==r["size"]
                assert not z.read(n+".execution.stdout") and int(z.read(n+".execution.status"))==want and h(z.read(n+".execution.stderr"))==r["stderr_sha256"]
            raw=arm.read(n+".execution.stderr");assert raw==host.read(n+".execution.stderr")
            if k in CASES:assert raw==cross.read(k+"-host"+("-observe" if obs else "")+".stderr")
            if obs:
                co,ee,ff,rr,st=parse(raw);assert co==ar[k]["counters"]==hr[k]["counters"] and ee==arm.read(n+".completed-edges.u16le")==host.read(n+".completed-edges.u16le")
                if k in CASES:assert ee==wasm.read(k+".trace.u16le") and len(ee)==8*wr[k]["completed_edges"]
                if k in FAULT:assert ff==[65536] and not rr and co["fault_depth"]==FAULT[k][1] and len(st)==FAULT[k][1]
                elif k in SYN:assert not ff and not rr and co["completed_edges"]==0 and len(st)==(255 if k=="short-depth-cap" else 1)
                else:assert not ff and rr==[want] and not st
                results[k]={"rc":want,"counts":co,"fault_values":ff,"trace_bytes":len(raw),"edge_sha256":h(ee),"actual_root_calls":ar[k]["results"][j]["actual_root_calls"],"actual_self_calls":ar[k]["results"][j]["actual_self_calls"]}
    return {"arm_members":len(arm.namelist()),"host_members":len(host.namelist()),"source_inputs":inp,"wasm_typed_inputs":wt,"typed_refusals":56,"actual":results,"scope":"exact bounded recursion; separate fault guards outside IsSafe; no full theorem"}
if __name__=="__main__":print(json.dumps(read(*sys.argv[1:]),indent=2))
