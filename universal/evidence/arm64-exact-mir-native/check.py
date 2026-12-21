#!/usr/bin/env python3
"""Read the original CI ZIP without running any archived ELF or repository code."""
import hashlib
import json
import re
import struct
import sys
from pathlib import Path
from zipfile import ZipFile

RUNS = {
    "first": (
        "842687eb0c271aa710b91884c4b298fb2221592d",
        58400, "a3954ac85c1c0e008f6deeac31791cbe931f2646772dcdff225af8b3051b5e2c",
    ),
    "final": ("b7584a5ad5ac62a5f4b56bc8d455c76ecd716ee0", 59652, "a5d664c7cc2f7fdc19e190ec1cbec6918eb30a3e5ae43e676455115e1cea7a63"),
}
INPUTS = {
    "branch.rt": "4a59e825c48b2a4c45d3cd2a4d716fe3330f937f315cb1c4514933ae0a7b355a",
    "import_case.rt": "42e6cd7051760d6050e9fc561c0826e4f57ffeeebe1b049e098dfb7f3d177fb2",
    "unresolved.rt": "c4057506187b8c198169ab8e0526d1a54b4e90e156db93e1112705bee6e121c2",
    "wrong_type.rt": "96de6d227a9fbb6547ab8593e911bc3900f4f0dc0541db6bc13149ccee8df263",
    "branch.antt": "c920cc2d27e2b2d75ec8ea078cd1e4f17a82cf105cb930b8a2d187afb8191519",
    "import_case.antt": "518deef3b6090e01684afde298f33bc9bd7723634771346718de5476719c003f",
    "unresolved.antt": "4621d02943802d3410762f2127ba8d612d9a41cd63024422458a1153c036e13e",
    "wrong_type.antt": "c24e52e543637e16ee913943c6e21f4d3cc109210d194949140c5ad1bad4c0d7",
    "core-named.sha256": "acac8d071d9623b26b188f7936c14367eca9d5309fddcfce93c0ac13d87b0c3f",
}
CONTROLS = {
    "unresolved": b"unknown input character",
    "wrong_type": b"unknown input character",
    "missing_target": b"unadmitted static target",
    "bad_scalar": b"invalid scalar constant",
    "uninitialized_cell": b"uninitialized storage",
    "closed_lifetime": b"out of lexical lifetime",
    "undefined_after_join": b"uninitialized scalar operand",
    "loop_not_in_subset": b"unsupported term: M.loop",
    "trailing_term": b"unexpected trailing tokens",
}
def sha(data):
    return hashlib.sha256(data).hexdigest()

def verify(which, path):
    commit,size,digest=RUNS[which]
    raw=path.read_bytes()
    assert len(raw)==size and sha(raw)==digest
    with ZipFile(path) as z:
        names=z.namelist()
        assert len(names)==len(set(names)) and z.testzip() is None
        assert all(not n.startswith("/") and ".." not in n.split("/") for n in names)
        data={n:z.read(n) for n in names}
    assert data["run.status"]==b"0\n" and data["run.stderr"]==b""
    assert data["run.stdout"]==data["receipt.json"]
    manifest={}
    for row in data["SHA256SUMS"].decode().splitlines():
        h,name=row.split("  ",1)
        name=name.removeprefix("./")
        assert name in data and name not in manifest
        manifest[name]=h
    mismatched={name for name,h in manifest.items() if sha(data[name])!=h}
    missing=set(data)-set(manifest)
    if which=="first":
        # Preserved evidence defect: the inner process hashed the outer log
        # before it was finalized. Whole-ZIP SHA covers the finalized log.
        assert mismatched=={"run.stdout"} and missing=={"run.status","SHA256SUMS"}
        assert manifest["run.stdout"]==sha(b"")
    else:
        assert not mismatched and missing=={"SHA256SUMS"}
    receipt=json.loads(data["receipt.json"])
    assert receipt["architecture"]=="aarch64" and receipt["commit"]==commit
    assert receipt["status"]=="verified" and receipt["observations_per_binary"]==131330
    assert data["commands/revision.stdout"].strip()==commit.encode()
    assert b"aarch64" in data["commands/host.stdout"] and data["commands/host.stdout"].startswith(b"Linux ")
    assert data["commands/compiler-host.stdout"]==b"aarch64-linux-gnu\n"
    for n,h in INPUTS.items():
        assert sha(data["input/"+n])==h
    orig=data["input/branch.antt"]
    token=b"(M.constant M.bool 1)"
    assert orig.count(token)==1 and data["input/branch-changed.antt"]==orig.replace(token,b"(M.constant M.bool 0)")
    assert data["generated/branch.S"] != data["generated/branch-changed.S"]
    assert receipt["control_status"]==dict.fromkeys(CONTROLS,2)
    for n,explanation in CONTROLS.items():
        pre="commands/refuse-"+n
        assert data[pre+".status"]==b"2\n" and not data[pre+".stdout"]
        assert explanation in data[pre+".stderr"] and data[pre+".command"]
        assert "generated/"+n+".S" not in data
    byte=bytes(range(256))
    table=byte*256 + b"".join(bytes([n])*256 for n in range(256)) + byte
    for n,value in (("original",7),("changed",2)):
        plan=bytes([value,19])+table
        pre="commands/execute-"+n
        assert data[pre+".status"]==b"0\n" and not data[pre+".stderr"]
        assert data[pre+".stdout"]==data["expected/"+n+".bin"]==plan
        r=receipt["results"][n]
        assert r["sha256"]==sha(plan) and r["bytes"]==len(plan) and r["first_entries"]==[value,19]
        elf=data["generated/"+n+".elf"]
        assert elf[:6]==b"\x7fELF\x02\x01" and struct.unpack_from("<HH",elf,16)==(2,183)
        assert r["binary_sha256"]==sha(elf)
        for caller,callee in [("18061","18060"),("18065","18064")]:
            disasm=data[f"commands/disassemble-{n}-{caller}.stdout"]
            assert re.search(rb"\bbl\s+[0-9a-f]+\s+<rattle_"+callee.encode()+rb">",disasm)
        assert re.search(rb"\bcbz\s",data[f"commands/disassemble-{n}-18060.stdout"])
        assert data[pre+".command"].strip().endswith((f"/{n}.elf").encode())
        if which!="first":
            match=re.search(rb"Maximum resident set size \(kbytes\):\s+(\d+)",data[pre+".time"])
            assert match and r["max_rss_kib"]==int(match[1])
    a=data["commands/execute-original.stdout"]
    b=data["commands/execute-changed.stdout"]
    assert a[1:]==b[1:] and a[0]==7 and b[0]==2
    # Five value-producing cases of the prior independent semantic evaluator.
    assert [a[0],a[1],a[2+7*256+2],a[2+65536+23*256+251],a[-1]]==[7,19,2,23,255]
    print(json.dumps({
        "archive":str(path),"zip_sha256":digest,"zip_members":len(names),
        "commit":commit,"results":receipt["results"],
        "controls_refused":len(CONTROLS),
        "scope":"verified archive, native AArch64 executable, two exact MIR programs",
    },sort_keys=True))
    return data

if __name__=="__main__":
    if len(sys.argv)!=3:
        raise SystemExit("usage: check.py first|final ARTIFACT.zip")
    verify(sys.argv[1],Path(sys.argv[2]))
