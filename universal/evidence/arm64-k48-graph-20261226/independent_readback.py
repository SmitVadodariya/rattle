"""Independent byte/seal/complete-edge K48 archive readback; no exporter reliance."""
from pathlib import Path,PurePosixPath
from zipfile import ZipFile
from io import BytesIO
from hashlib import sha256
import sys,json,re,struct,stat
CASES=("exact","wrong_route","wrong_tail","cast_fault","leaf_overflow","bridge_overflow")
VALID={"exact":51,"wrong_route":4,"wrong_tail":5}
FAULT={"cast_fault":(1,35003),"leaf_overflow":(2,70000),"bridge_overflow":(2,33147)}
SYN=("signed-probe","signed-probe-sign-erased","signed-probe-high-clean","signed-probe-high-dirty")
def sha(b):return sha256(b).hexdigest()
def archive(data,digest,n,man,prefix="",extra=()):
    assert sha(data)==digest
    z=ZipFile(BytesIO(data));names=z.namelist()
    assert z.testzip() is None and len(set(names))==len(names) and (n is None or len(names)==n)
    assert all(not PurePosixPath(i.filename).is_absolute() and ".." not in PurePosixPath(i.filename).parts and not stat.S_ISLNK(i.external_attr>>16) for i in z.infolist())
    if man:
        seen=set()
        for row in z.read(man).decode().splitlines():
            h,name=row.split("  ",1);assert name.startswith(prefix);name=name[len(prefix):]
            assert name not in seen and sha(z.read(name))==h;seen.add(name)
        assert set(names)==seen|{man,*extra}
    return z
def signed(v):return v if v<2**63 else v-2**64
def parsed(raw):
    counts=dict(leaf_entries=0,leaf_returns=0,bridge_entries=0,bridge_returns=0,complete_edges=0,loop_headers=0,structured_exits=0)
    faults=[];probes=[];leaf=None;bridge=None;bridge_leaf=None;returns=[];edges=bytearray();events=[]
    for line in raw.decode().splitlines():
        if line.startswith("typed-fault "):events.append(line);continue
        k,*hexes=line.split();assert len(hexes)==3
        a,b,c=[signed(int(x,16)) for x in hexes]
        if k=="b":
            assert bridge is None and leaf is None and -128<=a<=127 and 0<=b<=65535 and c==0
            bridge=(a,b);bridge_leaf=None;counts["bridge_entries"]+=1
        elif k=="l":
            assert leaf is None and 0<=a<=255 and 0<=b<=65535 and c==0
            if bridge:assert (a,b)==(abs(bridge[0]),bridge[1])
            leaf=(a,b);counts["leaf_entries"]+=1
        elif k=="L":
            assert leaf==(a,b)
            v=3*a+5*b if a<b else 7*a+11*b
            assert 0<=v<=65535 and c==v
            if bridge:bridge_leaf=c
            leaf=None;counts["leaf_returns"]+=1;counts["complete_edges"]+=1;edges+=struct.pack("<iiii",0,a,b,c)
        elif k=="B":
            assert leaf is None and bridge==(a,b) and bridge_leaf is not None
            assert 0<=bridge_leaf<=32767 and c==(2*a-bridge_leaf if a<0 else bridge_leaf+3*a) and -32768<=c<=32767
            bridge=None;bridge_leaf=None;counts["bridge_returns"]+=1;counts["complete_edges"]+=1;edges+=struct.pack("<iiii",1,a,b,c)
        elif k=="T":counts["loop_headers"]+=1
        elif k=="X":assert b==1;counts["structured_exits"]+=1
        elif k=="F":assert bridge is not None and c==0;faults.append((a,b))
        elif k=="P":assert leaf is None and bridge is None;probes.append((a,b,c))
        elif k=="R":assert leaf is None and bridge is None;returns.append(a)
        else:assert k=="S"
    assert (leaf is None and bridge is None) or faults
    return counts,faults,probes,returns,bytes(edges),events
def readback(native_path,host_path,partial_path,cross_path,wasm_path):
    arm_data=Path(native_path).read_bytes();host_data=Path(host_path).read_bytes();partial_data=Path(partial_path).read_bytes();cross_data=Path(cross_path).read_bytes();wasm_data=Path(wasm_path).read_bytes()
    arm=archive(arm_data,"585b5510eb59ee96610467e80e84f195a995695a7f27493a84acef90ccaa2ddf",None,"SHA256SUMS")
    host=archive(host_data,"6875952d575de124e4e0b5bc59c69b175349e053279f250a3ffeba694e64fccb",399,"SHA256SUMS")
    partial=archive(partial_data,"b3fd461b9d3174286657be667a37b7c3274dbe68d189570f7d9d2aca779497bb",80,None)
    prior=archive(cross_data,"feb0948222c443968529566e511f117b588b3d23c9c3455126a3afb509d40051",231,"manifest","./")
    original=archive(prior.read("original-k48.zip"),"4be63b7ad68b80e471ed0f98c7841281967f9b98e0b586e77db86eafa30e10c2",169,"SHA256SUMS",extra=("terminal.tsv",))
    wasm=archive(wasm_data,"6dbf3f458e205b0e29b03ec986b059e352ddb07f3e140c5ea8d529c11fb42195",50,"SHA256SUMS")
    assert original.read("terminal.tsv")==b"complete\t0\n"
    assert b"aarch64" in arm.read("host.txt") and b"x86_64" in host.read("host.txt")
    assert arm.read("revision.txt")==host.read("revision.txt")==b"b17ea517a14d939c2d988f82f532c14ea20d6c5a\n"
    source_count=0;wasm_typed=0
    for k in ("leaf","bridge",*CASES):
        suffix=[".rt",".mir",".jsonl",".status",".stderr"]
        if k in CASES:suffix+=[".native.elf",".native.status",".native.out",".native.err",".interp.status",".interp-process.status",".interp.out",".interp.err"]
        for s in suffix:
            n=k+s;assert arm.read(n)==host.read(n)==prior.read(n)==original.read(n);source_count+=1
            if s in (".rt",".mir",".jsonl"):assert original.read(n)==wasm.read(n);wasm_typed+=1
        assert json.loads(original.read(k+".jsonl").splitlines()[0])["target_authorized"] is False
        assert original.read(k+".status")==b"0\n"
        assert arm.read(k+".c")==host.read(k+".c")==prior.read(k+".c")
    for n,m in (("original-gate.json","gate.json"),("source-reader.rt","reader.rt"),("original-manifest.txt","SHA256SUMS"),("original-terminal.tsv","terminal.tsv")):
        assert arm.read(n)==host.read(n)==prior.read(n)==original.read(m);source_count+=1
    assert source_count==92 and wasm_typed==24
    for n in partial.namelist():
        assert not ".execution." in n and not (n.endswith(".elf") and not n.endswith(".native.elf"))
        if n in arm.namelist() and not "-fresh-original-" in n:assert partial.read(n)==arm.read(n)
    for n in ("build.py","run.py","aarch64-entry.S","probe.c","probe-aarch64.S","probe-x86_64.S","README.md"):assert arm.read(n)==host.read(n)
    for n in ("lower.py","build.py","validate.py","fault.c","trace.c","trace.h","x64-entry.S"):assert arm.read("generator/"+n)==host.read("generator/"+n)==prior.read("src/rv64-k48-graph/"+n)
    ares=json.loads(arm.read("results.json"));hres=json.loads(host.read("results.json"));wasmobs=json.loads(wasm.read("observations.json"))
    assert json.loads(arm.read("source-receipt.json"))==json.loads(host.read("source-receipt.json"))
    assert sum(x["rejected_typed_mutations"] for x in json.loads(arm.read("refusals.json")).values())==81
    results={}
    for k in (*CASES,*SYN):
        syn=k in SYN;want_code=VALID.get(k,-4 if k in FAULT or k.startswith("signed-probe-high") else 95 if k.endswith("sign-erased") else 51)
        if not syn:
            want_orig=VALID.get(k,43);assert host.read(k+".original-replay.status")==original.read(k+".native.status")==f"{want_orig}\n".encode()
            for stream in ("stdout","stderr"):assert not host.read(k+".original-replay."+stream)
            assert b"INTERP" not in host.read(k+".original-replay.elf.info")
            assert arm.read(k+".prior-wasm.trace.i32le")==wasm.read(k+".trace.i32le")
        for j,observed in enumerate((True,) if syn else (False,True)):
            name=k+("-observe" if observed else "")
            for zi,ma,rec in ((arm,183,ares[k]["results"][j]),(host,62,hres[k]["results"][j])):
                elf=zi.read(name+".elf")
                assert elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",elf,16)==(2,ma) and sha(elf)==rec["sha256"] and len(elf)==rec["size"]
                assert not zi.read(name+".execution.stdout") and zi.read(name+".execution.status")==f"{want_code}\n".encode()
                assert sha(zi.read(name+".execution.stderr"))==rec["stderr_sha256"] and len(zi.read(name+".execution.stderr"))==rec["stderr_length"]
            b=arm.read(name+".execution.stderr");assert b==host.read(name+".execution.stderr")
            if not syn:assert b==prior.read(k+"-host"+("-observe" if observed else "")+".stderr")
            if observed:
                counts,faults,probes,returned,edges,events=parsed(b)
                assert counts==ares[k]["counters"]==hres[k]["counters"]
                if not syn:
                    assert edges==arm.read(name+".completed-edges.i32le")==host.read(name+".completed-edges.i32le")==wasm.read(k+".trace.i32le")
                    assert len(edges)==16*wasmobs[k]["total_completed_edges"]==counts["complete_edges"]*16
                if k in FAULT:
                    assert faults==[FAULT[k]] and not returned and not probes and len(events)==1
                elif k.startswith("signed-probe-high"):
                    assert faults==[(2,200000)] and not returned and not probes and "mixlib::mix@3.2" in events[0]
                    assert b"0000000000009c40" in b
                else:assert not faults and returned==[want_code]
                if k=="signed-probe":assert len(probes)==16 and all(a==b for _,a,b in probes)
                if k=="signed-probe-sign-erased":assert len(probes)==1 and probes[0][1]!=probes[0][2]
                results[k]={"return":want_code,"counts":counts,"faults":faults,"fault_diagnostics":events,"probe_rows":probes,"trace_bytes":len(b),"completed_edges_sha256":sha(edges),"arm_actual_direct_call_sites":ares[k]["results"][j]["actual_direct_call_sites_root_bridge_leaf"],"arm_actual_backwards_branch_count":ares[k]["results"][j]["actual_backwards_branch_count"]}
    assert arm.read("signed-probe-high-clean-observe.execution.stderr")==arm.read("signed-probe-high-dirty-observe.execution.stderr")
    return {"native_members":len(arm.namelist()),"fresh_x64_members":len(host.namelist()),"initial_partial_members":len(partial.namelist()),"original_members":len(original.namelist()),"prior_cross_members":len(prior.namelist()),"wasm_members":len(wasm.namelist()),"source_inputs":source_count,"wasm_source_inputs":wasm_typed,"typed_refusals":81,"arm_sha256":sha(arm_data),"fresh_x64_sha256":sha(host_data),"initial_partial_sha256":sha(partial_data),"actual":results,"scope":"valid graph roots original native x64/interpreter and native ARM64 exact outputs, actual completed edges byte-identical independently observed Wasm, separate guard faults outside original IsSafe; no generalized port/theorem"}
if __name__=="__main__":print(json.dumps(readback(*sys.argv[1:]),indent=2))
