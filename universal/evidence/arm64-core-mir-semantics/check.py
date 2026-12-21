#!/usr/bin/env python3
"""Read and compare the untouched native evaluator receipts without executing archived binaries."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from zipfile import ZipFile

META = {"aarch64":{"id":17465695600,"job":156992891711,"size":18632,"digest":"ca4f36f3e8aa53f683fb4811afbc26f01a0f47a3d5b472b722c4b45287dc241f","peak":169044},"x86_64":{"id":17466100168,"job":156992892042,"size":18643,"digest":"2107c0fdb70539de8fa6d30e48ad4a4453a5ce6c260a541976d1bf3975063615","peak":173212}}
EXPECTED = {
    "branch_entry":"7:1:6:6:5:6:0", "import_entry":"19:1:2:2:2:2:0",
    "choose_false":"2:0:3:3:2:3:0", "choose_true":"23:0:3:3:2:3:0",
    "pass_max":"255:0:1:1:1:1:0", "absent_function":"fault", "zero_fuel":"fuel-exhausted",
}
MIR = {
    "branch":"c920cc2d27e2b2d75ec8ea078cd1e4f17a82cf105cb930b8a2d187afb8191519",
    "import_case":"518deef3b6090e01684afde298f33bc9bd7723634771346718de5476719c003f",
}
OLD = {
    "aarch64":"5c960cfadc606f88dd926ca71681e0e5a5cc1713f09a4edf5bff4656596a8183",
    "x86_64":"fc073ccf978be894dc68898093bc4a5760cf70b11c391dc8580bd285825b47c4",
}
assert len(sys.argv) in (3,5)
ports = {}
for i,arch in enumerate(("aarch64","x86_64")):
    path = Path(sys.argv[1+i])
    raw = path.read_bytes()
    assert len(raw) == META[arch]["size"] and sha256(raw).hexdigest() == META[arch]["digest"]
    with ZipFile(path) as z:
        assert z.testzip() is None and len(z.namelist()) == len(set(z.namelist()))
        d = {n:z.read(n) for n in z.namelist()}
    assert d["exit.status"] == d["observations.status"] == b"0\n"
    assert d["host.txt"].splitlines()[0].split()[-1] == arch.encode()
    assert b"0f146900552bc7060e93a9210b1469dee3e9e6c6" in d["host.txt"]
    assert (b"AArch64" if arch=="aarch64" else b"X86-64") in d["elf.txt"]
    for case,digest in MIR.items():
        b = d[f"portable/{case}.antt"]
        assert sha256(b).hexdigest() == digest and b.rstrip(b"\n") in d["portable/semantic-driver.antt"]
    for case,want in EXPECTED.items():
        assert d[f"cases/{case}.status"] == b"0\n"
        assert json.loads(d[f"cases/{case}.stdout"]) == want
        print(arch, case, want, "process exit 0")
    if len(sys.argv)==5:
        old = Path(sys.argv[3+i])
        assert sha256(old.read_bytes()).hexdigest() == OLD[arch]
        with ZipFile(old) as z:
            for case in ("import_entry","pass_max","absent_function","zero_fuel"):
                assert z.read(f"cases/{case}.status") == d[f"cases/{case}.status"]
                assert z.read(f"cases/{case}.stdout") == d[f"cases/{case}.stdout"]
    ports[arch] = {n:b for n,b in d.items() if n.startswith("portable/")}
assert ports["aarch64"] == ports["x86_64"] and len(ports["aarch64"]) == 9
print("Original native artifacts verified; nine portable files byte-identical.")
