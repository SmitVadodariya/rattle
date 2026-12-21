#!/usr/bin/env python3
"""Independent verification of the original P1 ARM64 evidence archive; no ELF execution."""
from hashlib import sha256
import json
from pathlib import Path
import re
import struct
import sys
from zipfile import ZipFile

SIZE=302735
ZIP_SHA="c5ee70be675ee866f3d9da64e0e950555701b5d400fd3882ac47f0eeaab8c090"
COMMIT="6bedce12a1f3f73953c8b571932dfcbb537bae38"
PINS={
    "compose-fixture.mir":"f9b698c75db4e9e4ab1eb5490d7500fb747f610d0d5dc45fe5069994bdd616f4",
    "compose-fixture.rt":"0742852414f56c264a1cae814403f73c3d1eb727fc6f29d60282c67df08d77cb",
    "compose.mir.txt":"977324cba99f5496b7b6511bd1f29daa43a1b918761c5f11e1dbbbba0a96d67a",
    "expected.txt":"688472f4542d333c577d5221aa5d0ff272ad24a28cb4e1c8384646fe81072985",
}
NAMES=("wrong-condition","oversized-bound","zero-step","duplicate-case","unreachable-case","wrong-exit","dead-address-use","invalid-field","wrong-geometry")
def h(b):return sha256(b).hexdigest()

def readback(p):
    raw=p.read_bytes()
    assert len(raw)==SIZE and h(raw)==ZIP_SHA
    with ZipFile(p) as z:
        names=z.namelist()
        assert len(set(names))==len(names) and z.testzip() is None
        assert all(not n.startswith("/") and ".." not in n.split("/") for n in names)
        data={n:z.read(n) for n in names}
    wanted={}
    for line in data["SHA256SUMS"].decode().splitlines():
        digest,name=line.split("  ",1)
        name=name.removeprefix("./")
        assert name not in wanted and h(data[name])==digest
        wanted[name]=digest
    assert set(data)=={"SHA256SUMS",*wanted}
    receipt=json.loads(data["receipt.json"])
    assert data["run.stdout"]==data["receipt.json"] and data["run.stderr"]==b"" and data["run.status"]==b"0\n"
    assert receipt["commit"]==COMMIT and receipt["architecture"]=="native AArch64 Linux"
    assert b"aarch64" in data["commands/host.stdout"] and data["commands/compiler-target.stdout"]==b"aarch64-linux-gnu\n"
    assert data["commands/revision.stdout"].strip()==COMMIT.encode()
    for n,digest in PINS.items():assert h(data["input/"+n])==digest
    assert data["input/terminal.tsv"]==b"complete\t0\n" and data["input/interpreter-result.txt"]==b"returned 0\n"
    assert data["input/native.stderr"]==data["input/interpret.stderr"]==b""
    ref=data["input/expected.txt"]
    assert ref==data["input/interpret.stdout"]==data["input/native-x64.txt"]
    assert json.loads(data["input/geometry.json"])=={"u32":[4,4],"pointer":[8,8],"pair":[8,4,0,4]}
    base=data["input/compose.mir.txt"]
    old=b"Copy(6), Constant(Int(U32), 5)";new=b"Copy(6), Constant(Int(U32), 4)"
    assert data["input/shorter.control.mir.txt"]==base.replace(old,new,1) and base.count(old)==1
    old=b"Store(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, 0)] }"
    new=b"Store(Place { pointer: Copy(5), ty: Term(0), projections: [Field(0, 1)] }"
    assert data["input/moved.control.mir.txt"]==base.replace(old,new,1) and base.count(old)==1
    inputs=[tuple(map(int,line.split())) for line in data["oracle/requests.txt"].splitlines()]
    assert len(inputs)==4265
    for n,limit,field,changed in (("original",5,0,0),("shorter",4,0,4265),("moved",5,1,4252)):
        expected=[]
        for a,b in inputs:
            fields=[a,b]
            value=fields[0]
            for count in range(limit):
                if count==0:value^=fields[1]
                elif count==1:value&=0x7fffffff
                else:value^=count
            fields[field]=value
            expected.append(fields[0]^fields[1])
        raw=data[f"commands/exec-{n}.stdout"]
        assert data[f"commands/exec-{n}.status"]==b"0\n" and not data[f"commands/exec-{n}.stderr"]
        assert raw==data[f"oracle/{n}.expected"] and list(map(int,raw.splitlines()))==expected
        assert sum(x!=y for x,y in zip(ref.splitlines(),raw.splitlines(),strict=True))==changed
        if n=="original":assert raw==ref
        elf=data[f"generated/{n}.elf"]
        assert elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",elf,16)==(2,183)
        result=receipt["results"][n]
        assert result["elf_sha256"]==h(elf) and result["stdout_sha256"]==h(raw)
        assert (result["rows"],result["bytes"],result["loop_limit"],result["post_write_field"],result["rows_changed_from_original"])==(4265,len(raw),limit,field,changed)
        view=data[f"commands/disasm-{n}.stdout"]
        assert re.search(rb"\bcmp\s+w6,\s*#0x"+str(limit).encode()+rb"\b",view)
        assert re.search(rb"\bb\.(cs|hs)\s",view) and len(re.findall(rb"\bb\.eq\s",view))==2
        assert re.search(rb"\badd\s+w6,\s*w6,\s*#0x1",view)
        assert len(re.findall(rb"\bstr\s+w[017],",view))==3 and len(re.findall(rb"\bldr\s+w[789],",view))==4
        stores=re.findall(rb"\bstr\s+w7,\s*(\[sp[^\]]*\])",view)
        assert len(stores)==1 and (stores[0]==b"[sp, #4]" if field else stores[0] in (b"[sp]",b"[sp, #0]"))
        assert not re.search(rb"\b(?:bl|blr|adr|adrp)\s",view)
        t=data[f"commands/exec-{n}.time"]
        k=re.search(rb"Maximum resident set size \(kbytes\):\s*(\d+)",t)
        assert k and int(k[1])==result["max_rss_kib"]
    assert sorted(receipt["refused"])==sorted(NAMES)
    for n in NAMES:
        t="commands/refuse-"+n
        assert data[t+".status"]==b"2\n" and not data[t+".stdout"] and b"not emitted:" in data[t+".stderr"]
        assert "generated/"+n+".S" not in data
    print(json.dumps({"archive_sha256":ZIP_SHA,"members":len(data),"commit":COMMIT,"results":receipt["results"],"geometry":json.loads(data["input/geometry.json"]),"refusals":len(NAMES)},sort_keys=True))

if __name__=="__main__":readback(Path(sys.argv[1]))
