"""Independent sealed K46 archive readback; counts and signed math derived from bytes."""
from pathlib import Path,PurePosixPath
from zipfile import ZipFile
from io import BytesIO
from hashlib import sha256
import sys,json,re,struct,stat
CASES=("exact","swapped","wrong_high","narrow_neg","narrow_pos","overflow_neg","overflow_pos")
VALID={"exact":42,"swapped":4,"wrong_high":5}
FAULT={"narrow_neg":(1,-129),"narrow_pos":(1,128),"overflow_neg":(2,-32769),"overflow_pos":(2,32768)}
def sha(b):return sha256(b).hexdigest()
def archive(data,digest,n,man,prefix="",extra=()):
    assert sha(data)==digest
    z=ZipFile(BytesIO(data));names=z.namelist()
    assert z.testzip() is None and len(set(names))==len(names) and (n is None or len(names)==n)
    assert all(not PurePosixPath(i.filename).is_absolute() and ".." not in PurePosixPath(i.filename).parts and not stat.S_ISLNK(i.external_attr>>16) for i in z.infolist())
    seen=set()
    for row in z.read(man).decode().splitlines():
        h,name=row.split("  ",1);assert name.startswith(prefix);name=name[len(prefix):]
        assert name not in seen and sha(z.read(name))==h;seen.add(name)
    assert set(names)==seen|{man,*extra}
    return z
def signed(v):return v if v<2**63 else v-2**64
def parsed(b):
    counts=dict(helper_entries=0,helper_returns=0,loop_headers=0,structured_exits=0)
    faults=[];probes=[];stack=None;returns=[]
    for line in b.decode().splitlines():
        if line.startswith("typed-fault "):continue
        k,*hexes=line.split();assert len(hexes)==3
        a,b,c=[signed(int(x,16)) for x in hexes]
        if k=="I":assert stack is None and -128<=a<=127 and -32768<=b<=32767;stack=(a,b);counts["helper_entries"]+=1
        elif k=="H":
            assert stack==(a,b)
            v=3*a-2*b if a<b else 5*a+3*b
            assert -32768<=v<=32767 and c==v
            stack=None;counts["helper_returns"]+=1
        elif k=="T":counts["loop_headers"]+=1
        elif k=="X":assert b==1;counts["structured_exits"]+=1
        elif k=="F":assert stack is not None and c==0;faults.append((a,b))
        elif k=="P":assert stack is None;probes.append((a,b,c))
        elif k=="R":assert stack is None;returns.append(a)
        else:assert k=="S"
    assert stack is None or faults
    return counts,faults,probes,returns
def readback(native_path,host_path,cross_path):
    arm_data=Path(native_path).read_bytes();host_data=Path(host_path).read_bytes();cross_data=Path(cross_path).read_bytes()
    arm=archive(arm_data,"59f59002a8de2854ceb007fc99107117dc53df9a1c8d7d9ff4dc9829bba2f6e3",None,"SHA256SUMS")
    host=archive(host_data,"99fc97a416533ff01fa8a8fd405ee1017b2e8647855d5a105da864bfc64c03c6",369,"SHA256SUMS")
    prior=archive(cross_data,"fffb914ae1511f89779ac20deadd367ff60c8e5c3f77ed723938915d397bb1bd",237,"manifest","./")
    original=archive(prior.read("original-k46.zip"),"5922dd4d213d7d6b0d7d1f967145d78a9542dbb5848b7b276153517fa7298179",175,"SHA256SUMS",extra=("terminal.tsv",))
    assert original.read("terminal.tsv")==b"complete\t0\n"
    assert b"aarch64" in arm.read("host.txt") and b"x86_64" in host.read("host.txt")
    assert arm.read("revision.txt")==host.read("revision.txt")==b"96a87cc3a0151e6a4af751e4d2af7179152cc710\n"
    source_count=0
    for k in ("helper",*CASES):
        suffix=[".rt",".mir",".jsonl",".status",".stderr"]
        if k!="helper":suffix+=[".native.elf",".native.status",".native.out",".native.err",".interp.status",".interp-process.status",".interp.out",".interp.err"]
        for s in suffix:
            n=k+s;assert arm.read(n)==host.read(n)==prior.read(n)==original.read(n);source_count+=1
        assert json.loads(original.read(k+".jsonl").splitlines()[0])["target_authorized"] is False
        assert original.read(k+".status")==b"0\n"
        assert arm.read(k+".c")==host.read(k+".c")==prior.read(k+".c")
    for n,m in (("original-gate.json","gate.json"),("source-reader.rt","reader.rt"),("original-manifest.txt","SHA256SUMS"),("original-terminal.tsv","terminal.tsv")):
        assert arm.read(n)==host.read(n)==prior.read(n)==original.read(m);source_count+=1
    assert source_count==100
    for n in ("build.py","run.py","aarch64-entry.S","probe.c","probe-aarch64.S","probe-x86_64.S","README.md"):
        assert arm.read(n)==host.read(n)
    for n in ("lower.py","build.py","validate.py","fault.c","trace.c","trace.h","x64-entry.S"):
        assert arm.read("generator/"+n)==host.read("generator/"+n)==prior.read("src/rv64-k46-signed/"+n)
    ares=json.loads(arm.read("results.json"));hres=json.loads(host.read("results.json"));pres=json.loads(prior.read("host-results.json"))
    assert json.loads(arm.read("source-receipt.json"))==json.loads(host.read("source-receipt.json"))
    assert sum(x["rejected_typed_mutations"] for x in json.loads(arm.read("refusals.json")).values())==71
    results={}
    for k in (*CASES,"signed-probe","signed-probe-sign-erased"):
        obs=k.startswith("signed-probe")
        want_code=VALID.get(k,-4 if k in FAULT else 95 if k.endswith("sign-erased") else 42)
        if not obs:
            want_orig=VALID.get(k,43);assert host.read(k+".original-replay.status")==original.read(k+".native.status")==f"{want_orig}\n".encode()
            for stream in ("stdout","stderr"):assert not host.read(k+".original-replay."+stream)
            assert b"INTERP" not in host.read(k+".original-replay.elf.info")
        for j,observed in enumerate((True,) if obs else (False,True)):
            name=k+("-observe" if observed else "")
            for zi,ma,rec in ((arm,183,ares[k]["results"][j]),(host,62,hres[k]["results"][j])):
                elf=zi.read(name+".elf")
                assert elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",elf,16)==(2,ma) and sha(elf)==rec["sha256"] and len(elf)==rec["size"]
                assert not zi.read(name+".execution.stdout") and zi.read(name+".execution.status")==f"{want_code}\n".encode()
                assert sha(zi.read(name+".execution.stderr"))==rec["stderr_sha256"] and len(zi.read(name+".execution.stderr"))==rec["stderr_length"]
            b=arm.read(name+".execution.stderr")
            assert b==host.read(name+".execution.stderr")
            if not obs:assert b==prior.read(k+"-host"+("-observe" if observed else "")+".stderr")
            if observed:
                counts,faults,probes,returned=parsed(b)
                assert counts==ares[k]["counters"]==hres[k]["counters"]
                if k in FAULT:
                    assert faults==[FAULT[k]] and not returned and not probes
                else:assert not faults and returned==[want_code]
                if k=="signed-probe":assert len(probes)==16 and all(a==b for _,a,b in probes)
                if k=="signed-probe-sign-erased":assert len(probes)==1 and probes[0][1]!=probes[0][2]
                results[k]={"return":want_code,"counts":counts,"faults":faults,"probe_rows":probes,"trace_bytes":len(b),"arm_actual_direct_call_sites":ares[k]["results"][j]["actual_direct_call_sites"],"arm_actual_backwards_branch_count":ares[k]["results"][j]["actual_backwards_branch_count"]}
    return {"native_members":len(arm.namelist()),"fresh_x64_members":len(host.namelist()),"original_members":len(original.namelist()),"prior_cross_members":len(prior.namelist()),"source_inputs":source_count,"typed_refusals":71,"arm_sha256":sha(arm_data),"fresh_x64_sha256":sha(host_data),"actual":results,"scope":"valid roots native x64/interpreter parity; separate guard fault evidence does not claim original x64 parity or general theorem"}
if __name__=="__main__":print(json.dumps(readback(*sys.argv[1:]),indent=2))
