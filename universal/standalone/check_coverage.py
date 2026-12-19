"""073. Measure old input correlations and exercise all low-bit pairs on pinned Wasm."""
import argparse
from base64 import b64decode
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
from random import Random
from struct import iter_unpack, pack
import subprocess
import sys
from tempfile import TemporaryDirectory

from check_targets import atomics, vectors, MASK
from check_archive import EVIDENCE, HERE, members, require
from check_scalar import inputs
from division import evaluate, pairs
from verify import validate


def reproduce():
    # Keep fixed edge inputs out of the generated-input measurements.
    scalar = list(iter_unpack("<II", inputs()))[49:]
    div = [(x,y) for i,(x,y,_) in enumerate(pairs()) if i % 2148 >= 100]
    raw = vectors()[0]
    vector = [(raw[864*n+4*i], raw[864*n+288+4*i]) for n in range(66) for i in range(7,n)]
    for name, rows, a, b, n in (("056",scalar,0,1,65536), ("059",div,0,1,65536),
                               ("036",vector,1,0,1711)):
        counts = Counter((x&1,y&1) for x,y in rows)
        require(counts == {(a,b):n}, name)
        print(name, "generated pair parity", dict(counts))
    old = iter_unpack("<8I", atomics()[0][64*32:])
    counts = Counter((a&1, int(a==c), b&1, d&1) for a,c,b,d,*_ in old)
    require(counts == {(0,0,1,0):96, (1,1,0,1):96}, "033")
    print("033 generated (old parity, success, desired parity, delta parity)", dict(counts))


def balanced(rng, bits, width, repeats):
    # Enumerate both low fields independently. Sample the remaining bits separately.
    rows = []
    mask = (1<<bits)-1
    for _ in range(repeats):
        for a in range(mask+1):
            for b in range(mask+1):
                x = rng.getrandbits(width-bits) << bits | a
                y = rng.getrandbits(width-bits) << bits | b
                rows.append((x,y))
    rng.shuffle(rows)
    counts = Counter((a&mask,b&mask) for a,b in rows)
    require(len(counts) == 1<<(bits*2) and set(counts.values()) == {repeats}, "balance")
    return rows


def division_rows(rng):
    for flag in range(32):
        width = 64 if flag & 1 else 32
        sign = 1 << (width-1)
        mask = sign*2-1
        # Nonzero upper words catch missing 32-bit truncation, including zero divisors.
        hi = 0 if width == 64 else 0x9e3779b1 << 32
        for x in (0, 1, 2, sign-1, sign, sign+1, mask-1, mask, mask//3, sign//2+1):
            for y in (0, 1, 2, 4, 16, sign-1, sign, sign+1, mask-1, mask):
                yield (x | hi, y | hi, flag)
        for x,y in balanced(rng, 5, 64, 2):
            yield x,y,flag


def atomic_test(rng):
    data, expected = bytearray(), bytearray()
    counts = Counter()
    sentinel = 0xa5a5a5a5
    for i in range(2048):
        a, b, d = [(rng.getrandbits(31)<<1) | ((i>>j)&1) for j in range(3)]
        success = (i>>3)&1
        different = (i>>4)%32
        match = a if success else a ^ (1 << different)
        counts[(a&1, int(match==a), b&1, d&1)] += 1
        after = b if match==a else a
        data.extend(pack("<8I", a, match, b, d, *([sentinel]*4)))
        expected.extend(pack("<8I", (after+d)&MASK, match, b, d, a, after, after, sentinel))
    require(len(counts)==16 and set(counts.values())=={128}, "atomic coverage")
    print("033 all 16 combinations x 128, failed comparisons differ in each of 32 positions")
    run("033/module.wasm", data, expected)


def run(name, data, expected):
    result = subprocess.run(["node", HERE/"coverage.cjs", name], input=data,
                            stdout=subprocess.PIPE, check=True, timeout=30).stdout
    require(result == expected, name)
    print(name, len(result), "bytes OK, sha256 input", sha256(data).hexdigest(),
          "output", sha256(result).hexdigest())


def sources(folder):
    rows = json.loads((EVIDENCE/"066-abi.json").read_bytes())
    saved = json.loads((EVIDENCE/"073-images.json").read_bytes())
    runs = 0
    for row in rows:
        if "abiZIP" in row:
            files = members(folder, row["abiZIP"])
            for name, image in saved.items():
                require(files[name]==b64decode(image["parts"][0],validate=True), name)
                require(sha256(files[name]).hexdigest()==image["sha256"], "digest")
            runs += 1
    require(runs==18 and len(saved)==2, "image sources")
    print("033 and 036 modules identical across all 18 archived ABI runs")


def native(data, expected):
    require(sys.byteorder=="little", "division.c host order")
    with TemporaryDirectory() as tmp:
        exe = Path(tmp)/"division"
        subprocess.run(["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror",
                        "-fsanitize=undefined","-fno-sanitize-recover=undefined",
                        HERE/"division.c","-o",exe], check=True, timeout=30)
        for stream, code, result in ((data,0,expected), (data[:23],2,b""),
                                     (pack("<QQQ",1,2,32),2,b""), (data[:25],2,expected[:16])):
            proc = subprocess.run([exe],input=stream,capture_output=True,timeout=30)
            require((proc.returncode,proc.stdout,proc.stderr)==(code,result,b""), "native stream")
    print("division.c GCC -O2 UBSan matched, invalid flag and two truncations rejected")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives",type=Path)
    parser.add_argument("--gcc",action="store_true")
    args = parser.parse_args()
    if args.archives:
        sources(args.archives)
    reproduce()
    rng = Random(73)
    scalar = balanced(rng,8,32,1)
    data = b"".join(pack("<II",x,y) for x,y in scalar)
    expected = b"".join(pack("<I",(x*y + y*y)&MASK) for x,y in scalar)
    print("056 and 036 all 65536 low byte pairs exactly once each")
    for name in ("scalar.wasm", "036/simd.wasm"):
        run(name,data,expected)
    atomic_test(rng)
    rows = list(division_rows(rng))
    data = b"".join(pack("<QQQ",*row) for row in rows)
    expected = b"".join(pack("<QQ",*evaluate(*row)) for row in rows)
    validate(rows,expected)
    print("059 32 flags x (100 boundaries + 1024 low 5-bit pairs twice), 68736 rows")
    run("division.wasm",data,expected)
    if args.gcc:
        native(data,expected)


if __name__ == "__main__":
    main()
