#!/usr/bin/env python3
from hashlib import sha256
from pathlib import Path
from sys import argv
from zipfile import ZipFile

raw = {}
for file, arch, size, digest in zip(argv[1:], ("aarch64", "x86_64"), (94523, 94550), (
    "b37c0eaf3f7e16c2f569bc68178bc71b2a93b1d0e66116546be922bfca327408",
    "3559a25894d688d2f41194d25757e49d614e5bfa76bb5535006828e1d7a5a61d",
), strict=True):
    data = Path(file).read_bytes()
    assert len(data) == size and sha256(data).hexdigest() == digest
    with ZipFile(file) as receipt:
        assert not any(n.startswith(("portable/mir/", "portable/parse/")) for n in receipt.namelist())
        assert b"host: " + arch.encode() + b"-unknown-linux-gnu\n" in receipt.read("host.txt")
        assert b"Exit status: 0\n" in receipt.read("build.log")
        raw[arch] = {n: receipt.read(n) for n in receipt.namelist() if n.startswith("portable/")}
assert raw["aarch64"] == raw["x86_64"]
print("Both exact launcher-failure receipts passed integrity; no frontend output was produced.")
