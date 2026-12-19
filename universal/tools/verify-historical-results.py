#!/usr/bin/env python3
"""Supplemental validation of retained public output data (no archived executables)."""
import collections
import hashlib
import importlib.util
import io
import itertools
import json
import re
import struct
import sys
import tarfile
import zipfile
from pathlib import Path

module_path=Path(__file__).with_name("independent-research-oracles.py")
spec=importlib.util.spec_from_file_location("oracles",module_path)
o=importlib.util.module_from_spec(spec)
spec.loader.exec_module(o)
MODEL=o.mode_orders()

def data_only(path, record):
    r=record["assets"]["evidence.tar.gz"]
    o.require(path.is_file() and path.stat().st_size==r["bytes"]<=32*1024*1024,"size mismatch")
    o.require(hashlib.sha256(path.read_bytes()).hexdigest()==r["sha256"],"digest mismatch")
    output={}
    with tarfile.open(path) as tar:
        for f in tar:
            if f.isdir():
                continue
            o.require(f.isfile() and 0<=f.size<=16*1024*1024,"Unexpected evidence member")
            k=f.name.removeprefix("./")
            o.require(k not in output,"duplicate member")
            with tar.extractfile(f) as src:
                output[k]=src.read()
    return output

def checksum_history(files, group, counts):
    require=o.require
    for path,data in files.items():
        if match:=re.fullmatch(r"019-(aarch64|riscv64)-(\d+)/actual\.bin",path):
            n=int(match[2])
            require(data==struct.pack("<Q",sum(range(n+1))+sum(range(2,10))),f"{group}: {path}")
            counts["019 ABI output"]+=1
        elif match:=re.fullmatch(r"024-(aarch64|riscv64)/actual\.bin",path):
            require(data==o.loop_oracle(files[path.rsplit("/",1)[0]+"/data.bin"]),f"{group}: {path}")
            counts["024 loop buffer"]+=1
        elif path=="031-results.json":
            o.trace(data)
            counts["031/032 worker trace"]+=1
        elif match:=re.fullmatch(r"033/(?:wasm|x86_64|aarch64|riscv64)\.bin|037/033\.bin",path):
            require(data==o.atomic_oracle(files["033/input.bin"]),f"{group}: {path}")
            counts["033/037 atomic buffer"]+=1
        elif path=="034/orders.json":
            actual=json.loads(data)
            require({k:{t:sorted(v) for t,v in x.items()} for k,x in actual.items()} ==
                    {k:{t:sorted(v) for t,v in x.items()} for k,x in MODEL.items()},f"{group}: {path}")
            counts["034 bounded model"]+=1
        elif re.fullmatch(r"035/(?:x86_64|aarch64|riscv64)\.txt|037/035-[1-5]\.txt",path):
            o.hist(data,MODEL)
            counts["035/037 observation file"]+=1
        elif re.fullmatch(r"036/(?:wasm|aarch64-128|riscv64-(?:128|256|512))\.bin|037/036\.bin",path):
            require(data==o.vector_oracle(files["036/input.bin"]),f"{group}: {path}")
            counts["036/037 vector buffer"]+=1

def recover(zbytes):
    with zipfile.ZipFile(io.BytesIO(zbytes)) as z:
        files={}
        n=0
        for entry in z.infolist():
            if entry.is_dir():
                continue
            n+=entry.file_size
            path=entry.filename.removeprefix("./")
            o.require(path not in files and n<=32*1024*1024,"unexpected recovered archive layout")
            files[path]=z.read(entry)
        return files

def transitions():
    # Different schedule construction than the research JS depth-first code.
    pairs=list(itertools.combinations(range(4),2))
    sc=collections.Counter()
    split=both=0
    for picks in pairs:
        ax,ay=picks
        bx,by=[i for i in range(4) if i not in picks]
        sc[(int(bx<ay),int(ax<by))]+=1
        # Both reads are before the other contender's claim instruction.
        zero=(ax<by and bx<ay)
        both+=zero
        split+=zero
    tso={}
    for fenced in (False,True):
        outcomes=set()
        for x,y,ry,rx in itertools.permutations(range(4)):
            if not fenced or (x<ry and y<rx):
                outcomes.add((int(y<ry),int(x<rx)))
        tso[fenced]=sorted(outcomes)
    o.require(sc=={(0,1):1,(1,0):1,(1,1):4} and both==split==4,"027/029 independent schedule census")
    o.require(tso=={False:[(0,0),(0,1),(1,0),(1,1)],True:[(0,1),(1,0),(1,1)]},"028 projection")
    # Direct case analysis of the visible prefixes of the writer's FIFO.
    writes=((0,1),(1,7),(0,2))
    view=lambda pairs,i: next((v for k,v in reversed(pairs) if k==i),0)
    forwarding=[[view(writes,0),view(writes,1),view(writes[:n],0),view(writes[:n],1)] for n in range(4)]
    o.require(forwarding==[[2,7,0,0],[2,7,1,0],[2,7,1,7],[2,7,2,7]],"028 own-latest versus drained prefix")
    print("027/028/029 independent: SC 6 schedules; TSO 4 vs 3 outcomes plus 4 forwarding states; CAS vs split 0 vs 4 double wins")

def mutations():
    state=0x12345678
    MASK=(1<<32)-1
    def prng():
        nonlocal state
        state=(state^(state*8192))&MASK
        state^=state//131072
        state=(state^(state*32))&MASK
        return state
    def apply(k,a,b):
        if k==0: return (a+b)&MASK
        if k==1: return (a-b)&MASK
        if k==2: return (a*b)&MASK
        if k==3: return a&b
        if k==4: return a|b
        if k==5: return a^b
        if k==6: return (a<<(b%32))&MASK
        if k==7: return ((a if a<1<<31 else a-(1<<32))//(1<<(b%32)))&MASK
        return a>>(b%32)
    edge=(0,1,2,31,32,63,64,127,255,65535,0x7fffffff,0x80000000,0xfffffffe,0xffffffff)
    fixed=tuple(itertools.product(edge,repeat=2))
    random_detected=domain_detected=prefix_detected=0
    silent=[]
    for n in range(1000):
        at=prng()%2
        chain=[(prng()%2,prng()%9) for _ in range(1+prng()%40)]
        new=[(chain[0][0],(chain[0][1]+1)%9)]+chain[1:]
        randoms=[(prng(),prng()) for _ in range(64)]
        def outcome(code,xy):
            value=xy[at]
            for local,op in code:
                value=apply(op,value,xy[local])
            return value
        def observe(sample):
            return any(outcome(chain,xy)!=outcome(new,xy) for xy in sample)
        found=observe(randoms)
        domain=found or observe(fixed)
        prefix=domain or any(outcome(chain[:1],xy)!=outcome(new[:1],xy) for xy in fixed)
        random_detected+=found
        domain_detected+=domain
        prefix_detected+=prefix
        if not prefix:
            o.require(chain[0]==(at,3) and new[0]==(at,4),"survivor not an identical-input AND/OR case")
            silent.append(n)
    o.require((random_detected,domain_detected,prefix_detected,len(silent))==(657,658,948,52),"009/010/011 census differs")
    print("009–011 independent exact seeded mutation corpus: 657 random / 658 added boundaries / 948 with prefix; 52 identity cases")

def main(index,base):
    records=json.loads(Path(index).read_text())["releases"]
    totals=collections.Counter()
    for record in records:
        tag=record["tag"]
        files=data_only(Path(base)/tag/"evidence.tar.gz",record)
        c=collections.Counter()
        checksum_history(files,tag,c)
        for k,z in files.items():
            if re.fullmatch(r"research-evidence-\d+-\d+\.zip",k):
                checksum_history(recover(z),f"{tag}:{k}",c)
        totals.update(c)
        print(tag,dict(c) if c else "no serialized inputs/results of the audited families; source rerun evidence only")
    print("historical trace/buffer totals",dict(totals),flush=True)
    transitions()
    mutations()

if __name__=="__main__":
    main(*sys.argv[1:])
