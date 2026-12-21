"""K35: standalone WASI driver for the pinned K34 pair; not a general Rattle linker."""
import base64
import hashlib
import io
import json
from pathlib import Path
import sys
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1] / "archive" / "k34"
PINS = {
    "x64": "d626dc1d50a14e4c53569206595778bff618306e97d552b1a91c666f7cd712a2",
    "oracle": "6f13c49c5caebb5a03dfdba83e9aa3a3ba8c6e56cdde79aa0aabae9f288e695c",
}
BASE = "3c9be228d1d71c9c9c98c9fd075c95cdf6aa1159866523438815e729745e44b0"
WITNESSES = {
    "exact.rt": "6c316eaf0e167017ef2e2f2180de8ad3997d34a68e55fad997695eca0a9c3ba4",
    "wrong.rt": "e9204ecfd6fa36782759e3e5c0d0d33723ef31e011d7424dde115ec5ee99543c",
    "exact-wrapper.mir": "83cb8a0e9cb8d2306db9ab3560830faddd02862a5078d54c8ca905cdd926424a",
    "wrong-wrapper.mir": "c09f7b81d569a2f259f20453818aed7ba0188e4cb7482a2a73808fb4bbf3f90c",
}
MAGIC = b"\0asm\1\0\0\0"

def require(ok, why):
    if not ok:
        raise ValueError(why)

def digest(data):
    return hashlib.sha256(data).hexdigest()

def load(name):
    raw = base64.b64decode((ROOT / (name + ".zip.b64")).read_bytes())
    require(digest(raw) == PINS[name], name + " original CI ZIP digest")
    return ZipFile(io.BytesIO(raw))

def u(n):
    require(0 <= n <= 16383, "out of scoped ULEB range")
    return bytes([n]) if n < 128 else bytes([(n & 127) | 128, n >> 7])

def uread(data, start):
    require(start < len(data), "unterminated ULEB")
    i = data[start]
    if i < 128:
        return i, start + 1
    require(start + 1 < len(data) and 0 < data[start+1] < 128, "noncanonical or out of range ULEB")
    return (i & 127) | (data[start + 1] << 7), start + 2

def field(b):
    return u(len(b)) + b

def section(i, b):
    return bytes([i]) + field(b)

def symbol(s):
    return field(s.encode("ascii"))

def code_bodies(data):
    n, p = uread(data, 0)
    out = []
    for _ in range(n):
        size, p = uread(data, p)
        out.append(data[p:p+size])
        p += size
    require(p == len(data), "incorrect code extent")
    return out

def close_relocations(bodies):
    # All supported call sites were enumerated from the pinned K34 disassembly:
    # function body index => (operand byte offset, former local function index).
    relocations = ((), (), ((15, 0),), ((13, 0), (21, 2), (27, 1)), ((14, 3),))
    require(len(bodies) == len(relocations), "unexpected original function count")
    copy = []
    for body, sites in zip(bodies, relocations):
        result = bytearray(body)
        for off, prior in sites:
            require(body[off-1:off+1] == bytes([0x10, prior]), "original call relocation")
            result[off] = prior + 1
        copy.append(bytes(result))
    return copy

def driver(wrong):
    # This fixed translation follows the two pinned original .rt/MIR wrappers.
    # [None, Some(0)..Some(255)] maps to K34's internal adapter [0, 1..256].
    # The selected fixture mutates the expectation only for Some inputs.
    def hx(s):
        return bytes.fromhex(s)
    return b"".join([
        hx("01 01 7f"),                       # one private loop-counter local
        hx("41 00 10 05 41 02 47"),           # None, through the real adapter
        hx("04 40 41 01 0f 0b"),              # first mismatch status 1
        hx("41 00 21 00 02 40 03 40"),        # initialize; block, loop
        hx("20 00 41 80 02 4f 0d 01"),        # unsigned i >= 256 ends loop
        hx("20 00 41 01 6a 10 05 41"),        # Some(i): pass i+1 to adapter
        b"\x03" if wrong else b"\x02",           # encoded expected Some(2)/Some(1)
        hx("47 04 40 41 02 0f 0b"),           # loop mismatch status 2
        hx("20 00 41 01 6a 21 00 0c 00 0b 0b"),
        hx("20 00 41 80 02 46 04 7f 41 1b 05 41 03 0b 0b"),
    ])

def compile_command(base, wrong):
    require(digest(base) == BASE and base[:8] == MAGIC, "not the exact K34 module")
    p = 8
    kept = {}
    while p < len(base):
        i = base[p]
        size, p = uread(base, p+1)
        require(p + size <= len(base), "section exceeds input")
        if i != 0:
            require(i not in kept, "duplicate section")
            kept[i] = base[p:p+size]
        p += size
    require(set(kept) == {1,3,5,7,10}, "unrecognized K34 section layout")
    require(kept[3] == b"\x05\0\1\1\1\1", "unrecognized K34 signatures")
    require(kept[7] == b"\1" + symbol("lent") + b"\0\4", "unrecognized K34 adapter")
    funcs = close_relocations(code_bodies(kept[10]))
    funcs.append(driver(wrong))
    # entry's sole host call happens after internal driver return + exact cell wipe.
    # Export memory for standard WASI; descriptor is unshared, min=max one page.
    funcs.append(bytes.fromhex("00 10 06 41 c0 00 41 00 3b 01 00 10 00 00 0b"))
    return b"".join([
        MAGIC,
        section(1, b"\5" + kept[1][1:] + bytes.fromhex("60 01 7f 00 60 00 01 7f 60 00 00")),
        section(2, b"\1" + symbol("wasi_snapshot_preview1") + symbol("proc_exit") + b"\0\2"),
        section(3, b"\7" + kept[3][1:] + b"\3\4"),
        section(5, kept[5]),
        section(7, b"\2" + symbol("memory") + b"\2\0" + symbol("_start") + b"\0\7"),
        section(10, b"\7" + b"".join(field(z) for z in funcs)),
    ])

def main(out):
    with load("x64") as wasm, load("oracle") as oracle:
        base = wasm.read("lent.wasm")
        require(oracle.read("summary.tsv").splitlines() == [b"exact\t27\treturned 27", b"wrong\t2\treturned 2"], "original native + interpreter status")
        for filename, pin in WITNESSES.items():
            require(digest(oracle.read(filename)) == pin, filename)
        products = {}
        for name in ("exact", "wrong"):
            product = compile_command(base, wrong=name == "wrong")
            (out / (name + ".wasm")).write_bytes(product)
            products[name] = {"bytes": len(product), "sha256": digest(product)}
        (out / "build.json").write_text(json.dumps({"source_sha256": WITNESSES, "input_ci_zip_sha256": PINS, "input_wasm_sha256": BASE, "products": products}, indent=2) + "\n")

if __name__ == "__main__":
    main(Path(sys.argv[1]))
