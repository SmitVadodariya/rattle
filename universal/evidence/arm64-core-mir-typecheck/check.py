#!/usr/bin/env python3
"""Verify original typed-MIR check archives without executing an archived CLI."""
import hashlib
from pathlib import Path
import sys
from zipfile import ZipFile

META = {"aarch64":{"size":6068,"job":"156977793777","id":"17461644629","digest":"2984cfb7e92be2e778d4722ba010180868685a1cbd9561ef0deaf11cbd75da18","cli":"1cb0a4e3e0365368f959aa91d04960d681e8d0af9c2f1d8e647ab5b5bd9d2267"},"x86_64":{"size":6090,"job":"156977793375","id":"17463197804","digest":"7ef958067af0ab5615472b973b3fd9381b18c4a7d1c5e966cfff6e27be7dc0d6","cli":"05cf78610df3c62c4d823236be1feb5e3daf8fb5f3d091710eafca3ab922d9c1"}}
MIR = {
    "branch": "c920cc2d27e2b2d75ec8ea078cd1e4f17a82cf105cb930b8a2d187afb8191519",
    "import_case": "518deef3b6090e01684afde298f33bc9bd7723634771346718de5476719c003f",
}
args = sys.argv[1:]
assert len(args) == 2
out = []
for arch, path in zip(("aarch64", "x86_64"), args, strict=True):
    meta = META[arch]
    raw = Path(path).read_bytes()
    assert len(raw) == meta["size"] and hashlib.sha256(raw).hexdigest() == meta["digest"]
    with ZipFile(path) as z:
        assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
        d = {n: z.read(n) for n in z.namelist()}
    assert d["exit.status"] == d["verdict.status"] == b"0\n"
    assert d["portable/verdict.stdout"] == d["portable/expected.txt"] == b'"true,true,false,false"\n'
    assert d["host.txt"].splitlines()[0].split()[-1] == arch.encode()
    assert b"d601029da10575809a8ec7c5f47ca3e68fe09643" in d["host.txt"]
    assert (b"AArch64" if arch == "aarch64" else b"X86-64") in d["elf.txt"]
    assert d["host-cli.sha256"].strip().decode() == meta["cli"]
    for case, digest in MIR.items():
        emitted = d[f"portable/{case}.antt"]
        assert hashlib.sha256(emitted).hexdigest() == digest
        assert emitted.rstrip(b"\n") in d["portable/independent-headers.antt"]
    out.append({n:v for n,v in d.items() if n.startswith("portable/")})
    print(arch, d["portable/verdict.stdout"].decode().strip(), meta["digest"])
assert out[0] == out[1] and len(out[0]) == 8
print("All eight portable original receipt files match.")
