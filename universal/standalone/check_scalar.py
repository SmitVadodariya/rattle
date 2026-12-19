"""064. Decode the 056 scalar loops. No ELF loading or execution by the host."""
from base64 import b64decode
from collections import Counter
from hashlib import sha256
from pathlib import Path
import json
import struct
import sys
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
N = 65585
PINS = {
    "aarch64.elf": "3cdace8e65b414ec17bbb6d6db03ccfeccd220a3a38f5723896643d8ef5e0faf",
    "riscv64.elf": "451ed1d5babc02fccb4b3c5fc09b71a946a313a99e5b3c57e52e9595e391c7a1",
    "scalar.wasm": "2fd86a5e51d82fdedac17cfb30d10d92615e273e24533debb9baa6ee01e9e64f",
}
ZIP = "835643f9ca716539e98a0ec7dd8104c7efd4dcbb976b44d62833296ae0f31222"


def require(ok, label):
    if not ok:
        raise ValueError(label)


def inputs():
    edge = (0, 1, 2, 2**31-1, 2**31, 2**32-2, 2**32-1)
    words = [v for a in edge for b in edge for v in (a, b)]
    seed = 39
    for _ in range(2 * 65536):
        seed = (1664525 * seed + 1013904223) % 2**32
        words.append(seed)
    return struct.pack(f"<{2*N}I", *words)


def images(data):
    src = json.loads((HERE.parent / "evidence/064-065-images.json").read_text())
    for name, pin in PINS.items():
        row = src[name]
        parts = [b64decode(x, validate=True) for x in row["parts"]]
        require(len(parts) == (2 if name.endswith(".elf") else 1), "image parts")
        image = data.join(parts)
        require(row["artifact"] == 17317350031 and sha256(image).hexdigest() == pin == row["sha256"], name)
        yield name, image


# Each key names a monomial. Only + and * on the low 32 bits are admitted.
# Sign extension on RV64 cannot affect these low bits or the SW that follows.
A, B = Counter(a=1), Counter(b=1)
EXPECTED = Counter(ab=1, bb=1)


def combine(op, left, right):
    if op == "add":
        return left + right
    require(op == "mul", "operation")
    out = Counter()
    for x, m in left.items():
        for y, n in right.items():
            out["".join(sorted(x+y))] += m*n
    return out


def wasm(image):
    # Exact type, export and length fields. Only the straight-line body varies.
    prefix = bytes.fromhex("0061736d0100000001070160027f7f017f03020100070501016600000a0c010a00")
    require(image.startswith(prefix) and len(image) == len(prefix)+9 and image[-1] == 11, "module")
    stack = []
    pos = len(prefix)
    while pos < len(image)-1:
        op = image[pos]
        pos += 1
        if op == 0x20:
            require(pos < len(image)-1 and image[pos] in (0, 1), "local")
            stack.append((A, B)[image[pos]])
            pos += 1
        else:
            require(op in (0x6a, 0x6c) and len(stack) >= 2, "stack")
            right, left = stack.pop(), stack.pop()
            stack.append(combine("add" if op == 0x6a else "mul", left, right))
    require(stack == [EXPECTED], "WASM expression")


def segment(image, machine, size, data):
    # This is a recognizer for two static little-endian fixtures, not an ELF loader.
    require(image[:7] == b"\x7fELF\x02\x01\x01", "ELF format")
    kind, isa, version, pc, ph = struct.unpack_from("<HHIQQ", image, 16)
    stride, count = struct.unpack_from("<HH", image, 54)
    require((kind, isa, version, ph, stride) == (2, machine, 1, 64, 56), "ELF header")
    headers = [struct.unpack_from("<IIQQQQQQ", image, ph+i*stride) for i in range(count)]
    loads = [h for h in headers if h[0] == 1]
    require(len(loads) == 2 and all(h[0] in (1, 0x70000003) for h in headers), "segments")
    (_, flags, off, base, _, filesz, memsz, _), rw = loads
    require(flags == 5 and off == 0 and base <= pc and filesz == memsz <= len(image), "text map")
    require(rw[1] == 6 and rw[5] == 0 and rw[6] >= 4*N and rw[3] >= base+memsz, "data map")
    start = pc-base
    end = start + 4*size
    src = base+filesz-len(data)
    require(end <= src-base and image[src-base:filesz] == data, "mapped inputs")
    require(src % 4 == rw[3] % 4 == 0 and rw[3]+4*N <= 2**64, "alignment or wrap")
    return pc, src, rw[3], list(struct.unpack_from(f"<{size}I", image, start))


def sx(x, bits):
    return x - (1 << bits) if x & (1 << (bits-1)) else x


def arithmetic(words, arm):
    regs = {3: A, 4: B, 5: A} if arm else {28: A, 29: B, 30: A}
    for w in words:
        if arm:
            # ADD Wd,Wn,Wm (no shift) or MADD Wd,Wn,Wm,WZR.
            op = {0x0b000000: "add", 0x1b007c00: "mul"}.get(w & 0xffe0fc00)
            dst, left, right = w & 31, (w >> 5) & 31, (w >> 16) & 31
        else:
            op = {0x3b: "add", 0x0200003b: "mul"}.get(w & 0xfe00707f)
            dst, left, right = (w >> 7) & 31, (w >> 15) & 31, (w >> 20) & 31
        require(op and dst in regs and left in regs and right in regs, "register or opcode")
        regs[dst] = combine(op, regs[left], regs[right])
    require(regs[5 if arm else 30] == EXPECTED, "stored polynomial")


def arm_loop(pc, src, dst, w):
    # ADRP/ADD pairs materialize input and output addresses.
    for i, address in enumerate((src, dst)):
        hi, lo = w[2*i:2*i+2]
        require(hi & 0x9f00001f == 0x90000000+i and lo & 0xffc003ff == 0x91000000+33*i, "ARM base")
        pages = sx(((hi >> 5 & 0x7ffff) << 2) | (hi >> 29 & 3), 21)
        require(((pc+8*i) & ~4095) + 4096*pages + (lo >> 10 & 4095) == address, "ARM address")
    # Save output, initialize count, LDP with +8, MOV W5,W3.
    require(w[4:9] == [0xaa0103e6, 0xd2800002 | ((N & 65535) << 5),
                       0xf2a00002 | ((N >> 16) << 5), 0x28c11003, 0x2a0303e5], "ARM setup")
    arithmetic(w[9:11], True)
    require(w[11:13] == [0xb8004425, 0xf1000442], "ARM store +4 or counter")
    require(w[13] & 0xff00001f == 0x54000001 and
            13 + sx(w[13] >> 5 & 0x7ffff, 19) == 7, "ARM loop edge")


def rv_loop(pc, src, dst, w):
    for i, address in enumerate((src, dst)):
        hi, lo = w[2*i:2*i+2]
        reg = 5+i
        require(hi & 4095 == (reg << 7 | 0x17) and
                lo & 0xfffff == (reg << 15 | reg << 7 | 0x13), "RV base")
        require(pc+8*i+sx(hi & ~4095, 32)+sx(lo >> 20, 12) == address, "RV address")
    # LUI/ADDIW form N. LW reads a and b. ADDI copies a to t5.
    require(w[4:9] == [0x103b7, 0x0313839b, 0x2ae03, 0x42ae83, 0xe0f13] and N == 0x10031, "RV setup")
    arithmetic(w[9:11], False)
    require(w[11:15] == [0x1e32023, 0x828293, 0x430313, 0xfff38393], "RV store or stride")
    b = w[15]
    offset = ((b >> 31) << 12 | (b >> 7 & 1) << 11 | (b >> 25 & 63) << 5 | (b >> 8 & 15) << 1)
    require(b & 0x01fff07f == 0x39063 and 4*15+sx(offset, 13) == 4*6, "RV loop edge")


def rejects(fn, *args):
    try:
        fn(*args)
    except ValueError as exc:
        return str(exc)
    raise RuntimeError("mutation accepted")


def main():
    data = inputs()
    bins = dict(images(data))
    if len(sys.argv) == 2:
        f = Path(sys.argv[1])
        require(sha256(f.read_bytes()).hexdigest() == ZIP, "archive pin")
        with zipfile.ZipFile(f) as z:
            for name, image in bins.items():
                require(z.read(name) == image, "artifact mismatch")
        print("056 ZIP matched all three reconstructed images")
    for name, isa, length, check, mutations in (
        ("aarch64.elf", 183, 14, arm_loop,
         [(1, 1<<12), (5, 32), (7, 1<<15), (9, 7<<16), (10, 7<<16),
          (10, 1<<10), (11, 1<<12), (12, 1<<10), (13, 1<<5)]),
        ("riscv64.elf", 243, 16, rv_loop,
         [(1, 1<<20), (5, 1<<20), (7, 1<<20), (9, 1<<20), (10, 1<<20),
          (10, 1<<25), (11, 1<<7), (12, 1<<20), (15, 1<<8)]),
    ):
        pc, src, dst, words = segment(bins[name], isa, length, data)
        check(pc, src, dst, words)
        reasons = Counter()
        for index, mask in mutations:
            bad = words.copy()
            bad[index] ^= mask
            reasons[rejects(check, pc, src, dst, bad)] += 1
        require(reasons["stored polynomial"] >= 2, "need semantic controls")
        print(name, hex(src), hex(dst), "ab + bb, stride 8/4,", N, "rows,", dict(reasons))
    code = bins["scalar.wasm"]
    wasm(code)
    # Re-execute the checked module on the independent corpus without writing an ELF.
    runner = """
        const b = require('node:fs').readFileSync(0);
        const {f} = new WebAssembly.Instance(new WebAssembly.Module(b.subarray(0,42))).exports;
        const result = Buffer.alloc((b.length-42)/2);
        for(let p=42;p<b.length;p+=8)
            result.writeUInt32LE(f(b.readUInt32LE(p),b.readUInt32LE(p+4))>>>0,(p-42)/2);
        process.stdout.write(result);
    """
    output = subprocess.run(["node","-e",runner],input=code+data,capture_output=True,
                            timeout=20,check=True).stdout
    expected = b"".join(struct.pack("<I", (a*b+b*b) % 2**32)
                        for a,b in struct.iter_unpack("<II",data))
    require(output == expected, "live WASM output")
    print("WASM output",len(output),"bytes",sha256(output).hexdigest())
    for i, mask in [(-3, 1), (-2, 6), (-5, 6), (-1, 1)]:
        bad = bytearray(code)
        bad[i] ^= mask
        rejects(wasm, bad)
    print("scalar.wasm ab + bb, 4 controls rejected")


if __name__ == "__main__":
    main()
