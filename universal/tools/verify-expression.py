"""Independent replay of the complete 056 output bytes from the release ZIP."""
import hashlib
import io
from pathlib import Path
import struct
import sys
import zipfile


def digest(b):
    return hashlib.sha256(b).hexdigest()


def check(ok, why):
    if not ok:
        raise ValueError(why)


def verify(files):
    check(files["revision.txt"].strip()==b"630b63f4d758ba03b91ee6b613b4e64bea019970", "revision")
    check(digest(files["main.rt"])=="710dbe4f7b13fa5c00193243ff2118a5b16d933024f6aff2fa1943dd6350006f", "fixture")
    edge = [0,1,2,(1<<31)-1,1<<31,(1<<32)-2,(1<<32)-1]
    pairs = [(a,b) for a in edge for b in edge]
    seed = 39
    for _ in range(65536):
        a = (seed*1664525+1013904223) % (1<<32)
        seed = (a*1664525+1013904223) % (1<<32)
        pairs.append((a,seed))
    check(list(struct.iter_unpack("<II",files["inputs.bin"]))==pairs,"inputs")
    words = [((a+b)*b) % (1<<32) for a,b in pairs]
    expected = struct.pack("<65585I",*words)
    for name in ("expected.bin","wasm.bin","aarch64.bin","riscv64.bin"):
        check(files[name]==expected,name)
    lines = b"".join(b"%d\n"%w for w in words)
    check(lines==files["wasm.stdout"] and digest(lines)=="9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da","stdout")


if __name__ == "__main__":
    data = Path(sys.argv[1]).read_bytes()
    check(digest(data)=="835643f9ca716539e98a0ec7dd8104c7efd4dcbb976b44d62833296ae0f31222","ZIP")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        files = {name:z.read(name) for name in z.namelist()}
        check(len(files)==len(z.namelist())==19,"inventory")
    check(sorted(files.pop("SHA256SUMS").decode().splitlines()) ==
          sorted(digest(v)+"  "+k for k,v in files.items()),"checksums")
    verify(files)
    for name in ("aarch64.bin","riscv64.bin","wasm.bin","inputs.bin","wasm.stdout"):
        bad = bytearray(files[name])
        bad[-1] ^= 1
        try:
            verify({**files,name:bad})
        except ValueError:
            continue
        raise ValueError("missed "+name)
    print("056 verified 65,585 rows on all targets and rejected 5 mutations")
