#!/usr/bin/env python3
"""Compare two untouched stage0 host receipt ZIPs, without executing archived code."""
import hashlib
from pathlib import Path
import re
from sys import argv
from zipfile import ZipFile

EXPECTED = b'"accept,accept,accept,reject,reject"\n'
FIVE = (
    "1af5dc15af4686f33acdd96780b5040dac03007357bca2f71660e3c27442f47d  reference/tests/programs/names/patterns.rt\n"
    "ce7c84f373d425fa76b4fa827b2a08940cc1a7a61627f43f7622fa630ce01b3a  reference/tests/programs/operators/division_and_bits.rt\n"
    "0ace10849a56ec2d38319b1af7c8deb1cbb87d8e60a7662962852191677d2005  reference/tests/programs/typing/inference.rt\n"
    "ebffe79f952c44125ce14dacefecfe16e139e5aaa30b7791cf7326134eaadeb3  reference/tests/programs/typing/inference.rt:truncated\n"
    "e77f0e0d2c4997431d076dc7ec4330d07b9cfaa0ea92efc40c7359f4f3a0e39a  malformed-header\n"
).encode("ascii")
NAMES = {
    "build.log", "cli.sha256", "elf.txt", "frontend.log", "frontend.txt",
    "host.txt", "listing.log", "listing.rt", "mounts.log", "source.sha256",
}
results = {}
for arch, file, machine in zip(
    ["aarch64", "x86_64"], argv[1:], [rb"AArch64", rb"X86-64"], strict=True,
):
    with ZipFile(file) as z:
        assert len(z.namelist()) == len(NAMES) and set(z.namelist()) == NAMES, z.namelist()
        assert z.testzip() is None
        r = {n: z.read(n) for n in NAMES}
    assert re.search(rb"^Machine:\s+[^\n]*" + machine, r["elf.txt"], re.M)
    assert b"host: " + arch.encode() + b"-unknown-linux-gnu\n" in r["host.txt"]
    assert r["host.txt"].splitlines()[0].split()[-1] == arch.encode()
    assert r["frontend.txt"] == EXPECTED
    assert r["source.sha256"] == FIVE
    assert len(r["listing.rt"]) > 1024 and b"pub const GROUP_3:" in r["listing.rt"]
    assert b"pub const BUILT_IN_BYTES:" in r["listing.rt"]
    assert re.fullmatch(rb"[0-9a-f]{64}  antt\n", r["cli.sha256"])
    assert b"Exit status: 0" in r["build.log"]
    assert b"Exit status: 0" in r["listing.log"]
    assert b"Exit status: 0" in r["frontend.log"]
    peak_kib = re.search(rb"Maximum resident set size \(kbytes\):\s+(\d+)", r["build.log"])[1]
    print(arch, "binary", r["cli.sha256"].split()[0].decode(), "peak_build_rss_kib", peak_kib.decode())
    zest = Path(file).read_bytes()
    assert hashlib.sha256(zest).hexdigest() == {
        "aarch64": "3701e8e63cf9983ab97cef17f030bc89714f4ae9e8839490742f29afcb084b02",
        "x86_64": "1a39538724bf932c72de5b1ff89190ae3b9e20657f43ec2ea07302efefdb7c9e",
    }[arch]
    assert b"7519245776094bbb1fed2370977ec7e333b882de\n" in r["host.txt"]
    assert r["mounts.log"] == b""
    print(arch, "zip", len(zest), hashlib.sha256(zest).hexdigest())
    results[arch] = r
for n in ["listing.rt", "frontend.txt", "source.sha256"]:
    x = results["aarch64"][n]
    assert x == results["x86_64"][n]
    if n == "listing.rt":
        assert hashlib.sha256(x).hexdigest() == "2a5acb1debb093a7256479eb12e43102df1d85501e24e9b339b794a7b73a36c5"
    print(n, len(x), hashlib.sha256(x).hexdigest())
