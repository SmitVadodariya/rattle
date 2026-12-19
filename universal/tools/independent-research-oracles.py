#!/usr/bin/env python3
"""Independent functional oracles for the public Rattle research fixtures.
Reads bytes/observations only from the historical release; never runs old binaries.
"""
import collections
import hashlib
import itertools
import json
import re
import struct
import subprocess
import sys
import tarfile
import tempfile
from pathlib import Path

MASK = (1 << 32) - 1
DIGEST = "28870e358b42b2912f210d3792636ba3090ee6725ba6497a300cbcd223ceef14"

def require(check, message):
    if not check:
        raise ValueError(message)

def release(path):
    require(path.stat().st_size == 1580087 and hashlib.sha256(path.read_bytes()).hexdigest() == DIGEST, "wrong research release")
    files = {}
    with tarfile.open(path) as tar:
        for member in tar:
            if member.isdir():
                continue
            require(member.isfile() and member.size <= 8 * 1024 * 1024, "unexpected release member")
            key = member.name.removeprefix("./")
            require(key not in files, "duplicate release member")
            with tar.extractfile(member) as entry:
                files[key] = entry.read()
    return files

def matching(a, b, label):
    require(a == b, label)

def atomic_oracle(data):
    require(len(data) == 256*32, "atomic input length")
    out = bytearray(data)
    for p in range(0, len(data), 32):
        before, comparator, desired, delta = struct.unpack_from("<4I", data, p)
        mid = desired if comparator == before else before
        struct.pack_into("<I", out, p, (delta + mid) & MASK)
        struct.pack_into("<3I", out, p+16, before, mid, mid)
    return bytes(out)

def vector_oracle(data):
    require(len(data) == 66*864, "vector input length")
    out = bytearray(data)
    for n in range(66):
        start = n*864
        a, b = struct.unpack_from(f"<{n}I", data, start), struct.unpack_from(f"<{n}I", data, start+288)
        # Distributive expansion instead of the fixture's direct multiplication.
        z = [(x*y+y*y) % (1 << 32) for x,y in zip(a,b)]
        struct.pack_into(f"<{n}I", out, start+576, *z)
    return bytes(out)

def loop_oracle(data):
    out = bytearray(data)
    start = 0
    for n in range(257):
        for k in range(4):
            begin = start + (4 if n & 1 else 0)
            end = begin + 4*n
            packet = struct.unpack_from(f"<{n}i", data, begin)
            require(data[end:end+16] == b"\xa5"*16, "input output/guard region")
            struct.pack_into("<q", out, end, sum(packet, 0))
            start = end + 16
    require(start == len(data) == 544832, "array test length")
    return bytes(out)

def trace(pdf):
    x = json.loads(pdf)
    require([x[k] for k in ("workers","rounds","batch","counter")] == [4,1024,16,65536], "031 header")
    require(len(x["winners"]) == 1024 and len(x["traces"]) == 4, "031 shape")
    by_ticket = [-1] * 65536
    zero_count = [0] * 1024
    for w,t in enumerate(x["traces"],1):
        require(len(t["tickets"]) == 16384 and len(t["observations"]) == 1024, "031 worker shape")
        require(all(a < b for a,b in itertools.pairwise(t["tickets"])), "031 nonmonotonic")
        for seq,q in enumerate(t["tickets"]):
            require(type(q) == int and 0 <= q < 65536 and by_ticket[q] < 0 and q//64 == seq//16, "031 ticket/round")
            by_ticket[q] = w
        for serial,value in enumerate(t["observations"]):
            winner = x["winners"][serial]
            require(type(winner)==int and 1 <= winner <= 4, "031 winner domain")
            require(value == (0 if w == winner else winner), "031 winner identity")
            zero_count[serial] += value == 0
    require(all(w > 0 for w in by_ticket) and zero_count == [1]*1024, "031 coverage")

def mode_orders():
    # Slots represent the chronological indices of writeData, writeFlag, readFlag, readData.
    out = {}
    for w,r in itertools.product(range(2),repeat=2):
        key = f"W{w}R{r}"
        q = out[key] = collections.defaultdict(list)
        for D,F,f,d in itertools.permutations(range(4)):
            if (w and F < D) or (r and d < f):
                continue
            perm = "".join(letter for _,letter in sorted(zip((D,F,f,d),"DFfd")))
            q[f"{int(F<f)},{int(D<d)}"].append(perm)
    require([len(t.get("1,0",[])) for t in out.values()] == [6,1,1,0], "034 partial-order counts")
    return out

def hist(data, model):
    rows = data.decode("ascii").strip().splitlines()
    require(len(rows)==4,"035 row count")
    for row, (label, out) in zip(rows,model.items()):
        tag,*fields = row.split()
        votes = list(map(int,fields))
        require(tag==label and len(votes)==4 and min(votes)>=0 and sum(votes)==131072, "035 counts")
        require(all(not n or f"{i//2},{i%2}" in out for i,n in enumerate(votes)), "035 observation outside model")

def replay(read, tag, model, archived):
    for arch in ("aarch64","riscv64"):
        for n in (0,1,2,7,31,64):
            p=f"019-{arch}-{n}/"
            z=struct.pack("<Q",sum(range(1,n+1))+sum(range(2,10)))
            matching(read(p+"actual.bin"),z,tag+" 019 independent formula")
        p=f"024-{arch}/"
        matching(read(p+"actual.bin"),loop_oracle(read(p+"data.bin")),tag+" 024 buffers")
    trace(read("031-results.json"))
    given=json.loads(read("034/orders.json"))
    matching({k:{t:sorted(v) for t,v in e.items()} for k,e in given.items()},
             {k:{t:sorted(v) for t,v in e.items()} for k,e in model.items()},tag+" 034 exact orders")
    for arch in ("x86_64","aarch64","riscv64"):
        hist(read(f"035/{arch}.txt"),model)
    aa=atomic_oracle(read("033/input.bin"))
    for arch in ("wasm","x86_64","aarch64","riscv64"):
        matching(read("033/"+arch+".bin"),aa,tag+" 033 complete bytes")
    vv=vector_oracle(read("036/input.bin"))
    for variant in ("wasm","aarch64-128","riscv64-128","riscv64-256","riscv64-512"):
        matching(read("036/"+variant+".bin"),vv,tag+" 036 complete bytes")
    if archived:
        matching(read("037/033.bin"),aa,"historical native ARM 033")
        matching(read("037/036.bin"),vv,"historical native ARM 036")
        for t in range(1,6):
            hist(read(f"037/035-{t}.txt"),model)
    print(f"{tag}: 019 (12 ABI), 024 (2 full buffers), 031/032 (1,024 races and 65,536 tickets), "
          f"033 (4 full buffers), 034 (all four order sets), 035 (12 count rows), 036 (5 full buffers)"
          + (", 037 (two native buffers and 20 count rows)" if archived else ""),flush=True)

def numerical_logs(logdir, source):
    # Independent shape/count audits on the supplied deterministic runners.
    expected={
        "003":3*(256**2+11**2), "004":7*265**2, "005":65536+5,
        "006":65536+(131072-65532)+5+3, "007":10*265**2+3*265+3+265**2+1025+265,
        "008":13*263**2, "009":1000*64, "016":257*4, "017":257*4, "018":65*4,
        "021":2*5*((2**4+4)+(2**8+8)), "022":65536,
        "030":6**3+6**2, "038":1025*64,
    }
    field={"003":"count","004":"total","005":"total","006":"total","007":"total","008":"total","009":"tests",
           "016":"cases","017":"cases","018":"cases","021":"cases","022":"byteMasks","030":"checks","038":"cases"}
    def logged(n,k):
        raw=(logdir/f"{n}.log").read_text()
        found=re.search(r'["\x27]?' + re.escape(k) + r'["\x27]?\s*[:=]\s*(\d+)', raw)
        require(found is not None,"no reported count "+n+":"+k)
        return int(found[1])
    for n,count in expected.items():
        matching(logged(n,field[n]),count,n+" arithmetic test count")
    neg=sum(n % vl != 0 for n in range(1025) for vl in range(1,65))
    matching(logged("038","negative"),neg,"038 tail negative count")
    prefixes=logged("011","prefixDetected")
    ids=re.search(r'equivalentProgramIds:\s*\[([\s\S]*?)\]', (logdir/"011.log").read_text())
    require(ids is not None, "011 survivor list")
    survivors=list(map(int,re.findall(r'\d+',ids[1])))
    require(len(set(survivors))==len(survivors)==1000-prefixes==52, "011 survivor census")
    matching(logged("010","prefixDetected"),prefixes,"010/011 census parity")
    # Compare scalar output derived from a separately written Python recurrence.
    edge=(0,1,2,(1<<31)-1,1<<31,MASK-1,MASK)
    pairs=list(itertools.product(edge,repeat=2))
    state=39
    for _ in range(65536):
        a=(1664525*state+1013904223)%(1<<32)
        b=(1664525*a+1013904223)%(1<<32)
        state=b
        pairs.append((a,b))
    vals=[(a*b+b*b)&MASK for a,b in pairs]
    matching(logged("039","count"),len(vals),"039 independent row count")
    matching(logged("039","mutants"),sum((a*b)&MASK != q for (a,b),q in zip(pairs,vals)),"039 mutant census")
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)/"python-decimals.txt"
        p.write_text("\n".join(map(str,vals))+"\n",encoding="ascii")
        cmd=["node",str(source/"040-compare-scalar.cjs"),str(p)]
        require("External output matched" in subprocess.check_output(cmd,text=True,timeout=30),"040 did not ingest independent output")
        vals[0] ^= 1
        p.write_text("\n".join(map(str,vals))+"\n",encoding="ascii")
        require(subprocess.run(cmd,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL,timeout=30).returncode != 0,"040 accepted changed external row")
    print("Independent count/census audits passed, and 040 accepted the Python oracle's 65,585 rows and rejected one changed row. No Rattle output used.")

def native(archive,source, model):
    pairs=(("033", "033-cross-atomics.cjs",
            r"\['aarch64','aarch64-linux-gnu-',\s*\['qemu-aarch64','-cpu','max'\],\x60([\s\S]*?)\x60\]",
            atomic_oracle),
           ("036", "036-vector.cjs",r"const arm=\x60([\s\S]*?)\x60;",vector_oracle))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for id,name,pattern,oracle in pairs:
            asm=re.search(pattern,(source/name).read_text())
            require(asm is not None, "missing reviewed ARM snippet "+name)
            (d/"input.bin").write_bytes(archive[f"{id}/input.bin"])
            raw='.text\n.global _start\n_start:\n'+asm[1]+'\n.data\n.balign 32\ndata:\n.incbin "input.bin"\n'
            subprocess.run(["as","-o","native.o","-"],input=raw.encode(),cwd=d,check=True,timeout=30)
            subprocess.run(["ld","-static","-o","native","native.o"],cwd=d,check=True,timeout=30)
            out=subprocess.check_output([str(d/"native")],cwd=d,timeout=30)
            matching(out,oracle(archive[f"{id}/input.bin"]),f"fresh native ARM {id}")
            matching(out,archive[f"037/{id}.bin"],f"historical/fresh native ARM {id}")
            print(f"fresh native ARM: {id}, {len(out)} exact output bytes",flush=True)
        exe=d/"concurrent"
        subprocess.run(["gcc","-std=c11","-O2","-pthread","-Wall","-Wextra","-Werror",str(source/"035-concurrent.c"),"-o",str(exe)],check=True,timeout=30)
        stale=0
        for t in range(5):
            out=subprocess.check_output([str(exe)],timeout=30)
            hist(out,model)
            stale+=int(out.decode().splitlines()[0].split()[3])
        print(f"fresh native ARM: 5 × 4 × 131072 sampled pairs; {stale} relaxed-only W0R0 (1,0) observations. No frequency or proof claim.",flush=True)

def main():
    mode, archive, source, work = sys.argv[1:]
    source=Path(source).resolve()
    files=release(Path(archive))
    model=mode_orders()
    if mode=="native":
        native(files,source,model)
    else:
        require(mode=="x64","unknown mode")
        replay(files.__getitem__,"PUBLISHED",model,True)
        root=Path(work)
        replay(lambda p:(root/p).read_bytes(),"FRESH",model,False)
        numerical_logs(root/"logs",source)

if __name__=="__main__":
    main()
