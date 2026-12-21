#!/usr/bin/env python3
"""Independently recheck the unmodified ARM64 CI artifact without executing it."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
from zipfile import ZipFile

SIZE=198837
ZIP_SHA="4ccf869a5950bb246cbc6e1fbfd511e3f5a1ebd76edbc3718e3ba5723cb6b302"
COMMIT="1c0ca8cf544fa2c72af5b9731ffe0b2c9891380c"
MIR_SHA="6a354624784cacc642b177dddc65717888a9ceda596f1c8f8c87adbf5340d293"
BINARY_SHA="f244af059daa2344e817db7104636984d3a194a13eb98b27c647c021147523e4"
SOURCE_SHA="20568188eda42089bac59bf3fa99ec7bfc7b6f56876446b995cacc9602f162aa"
REFERENCE_SHA="d146cb5cf8fcdc9b672ce9dc8385f039436d5fcf82d85581be363afc29df1e52"
TABLE=(270544960,288576887,2007651788,19088743,1432778496,2779096485,3873885371)
NEGATIVES=("guard-order","wrong-count","duplicate-init","nonlocal-access","invalid-disjoint-marker","after-close-access","extra-body","foreign-layout")

def h(b): return sha256(b).hexdigest()

def readback(p):
    raw=p.read_bytes()
    assert len(raw)==SIZE and h(raw)==ZIP_SHA
    with ZipFile(p) as z:
        names=z.namelist()
        assert z.testzip() is None and len(names)==len(set(names))
        assert all(not n.startswith("/") and ".." not in n.split("/") for n in names)
        files={n:z.read(n) for n in names}
    m={}
    for line in files["SHA256SUMS"].decode().splitlines():
        digest,name=line.split("  ",1); n=name.removeprefix("./")
        assert n not in m and h(files[n])==digest
        m[n]=digest
    assert set(files)=={"SHA256SUMS",*m}
    r=json.loads(files["receipt.json"])
    assert r["commit"]==COMMIT and r["architecture"]=="native AArch64 Linux"
    assert files["run.status"]==b"0\n" and not files["run.stderr"] and files["run.stdout"]==files["receipt.json"]
    assert files["commands/commit.stdout"].strip()==COMMIT.encode()
    assert b"aarch64" in files["commands/host.stdout"] and files["commands/host.stdout"].startswith(b"Linux ")
    assert h(files["input/index-fixture.rt"])==SOURCE_SHA
    assert h(files["input/index.mir.txt"])==MIR_SHA
    assert h(files["input/index-fixture.mir"])==BINARY_SHA
    assert files["input/terminal.tsv"]==b"complete\t0\n" and files["input/interpreter-result.txt"]==b"returned 0\n"
    ref=files["input/native-x64.txt"]
    assert h(ref)==REFERENCE_SHA and ref==files["input/interpret.stdout"]==files["input/expected.txt"]
    assert files["input/native.stderr"]==files["input/interpret.stderr"]==b""
    a=json.loads(files["input/geometry.json"])
    assert a["usize"]==a["pointer"]==[8,8] and a["u32"]==[4,4] and a["arrays"][6]==[7,28,4,4]
    assert a["arrays"]==[[n,4*n,4,4] for n in range(1,33)]
    for mode,length,n in (("original-baseline",7,4265),("original-lp64",7,5918),("three-cell-lp64",3,5918)):
        sample=[tuple(map(int,line.split())) for line in files[f"oracle/{mode}.input"].splitlines()]
        assert len(sample)==n
        observed=files[f"commands/exec-{mode}.stdout"]
        actual=list(map(int,observed.splitlines()))
        expected=[(TABLE[i]^v)&0x7fffffff if i<length else 0xffffffff for i,v in sample]
        assert len(actual)==n and actual==expected and observed==files[f"oracle/{mode}.expected"]
        assert files[f"commands/exec-{mode}.status"]==b"0\n" and not files[f"commands/exec-{mode}.stderr"]
        assert files[f"commands/exec-{mode}.command"].strip().split(b" < ",1)[0].endswith(b".elf")
        state=r["observations"][mode]
        assert state["observations"]==n and state["accepted"]==sum(i<length for i,v in sample)
        assert state["stdout_sha256"]==h(observed) and state["stdout_bytes"]==len(observed)
        if mode=="original-baseline":
            assert observed==ref
        else:
            assert all(any(i==wide and out==0xffffffff for (i,_),out in zip(sample,actual,strict=True))
                       for wide in (2**32,2**63,2**64-1))
    for mode,length in (("original",7),("three-cell-control",3)):
        elf=files[f"generated/{mode}.elf"]
        assert elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",elf,16)==(2,183)
        d=files[f"commands/disassemble-{mode}.stdout"]
        assert re.search(rb"\bcmp\s+x0,\s*#0x"+str(length).encode()+rb"\b",d)
        assert re.search(rb"\bb\.(?:cs|hs)\s",d)
        assert len(re.findall(rb"\bstr\s+w9,",d))==length
        assert re.search(rb"\bldr\s+w9, \[sp, x0, lsl #2\]",d)
        assert not re.search(rb"\bbl(?:r)?\s",d)
    assert sorted(r["refused_before_emission"])==sorted(NEGATIVES)
    for name in NEGATIVES:
        c=f"commands/refuse-{name}"
        assert files[c+".status"]==b"2\n" and not files[c+".stdout"] and b"not emitted: " in files[c+".stderr"]
        assert f"generated/{name}.S" not in files
    print(json.dumps({"commit":COMMIT,"artifact_sha256":ZIP_SHA,"members":len(files),"outputs":r["observations"],"refused":len(NEGATIVES)},sort_keys=True))

if __name__=="__main__":
    readback(Path(sys.argv[1]))
