"""072. Reconstruct expected target data from the experiments, without executing ELF."""
from argparse import ArgumentParser
from collections import Counter
from itertools import permutations, product
import json
from pathlib import Path
import runpy
from struct import iter_unpack, pack, pack_into

from check_archive import EVIDENCE, HERE, members, require, trial
from check_scalar import inputs

TRACE = runpy.run_path(str(HERE.parent / "research/032-replay.py"))
MASK = 2**32 - 1
ARM, RV = "aarch64", "riscv64"


def random_words(seed):
    while True:
        seed = (1664525 * seed + 1013904223) & MASK
        yield seed


def loops():
    source, result = bytearray(), bytearray()
    # Build each array by extending a prefix of one of four infinite sequences.
    for n in range(257):
        for pattern in (
            [(i * 0x9e3779b1 & MASK) for i in range(1, n+1)],
            [1 << 31] * n, [MASK >> 1] * n, ([1, MASK] * n)[:n],
        ):
            encoded = b"\xa5" * ((4*n) % 8) + pack(f"<{n}I", *pattern)
            total = sum(x if x < 2**31 else x - 2**32 for x in pattern)
            source.extend(encoded + b"\xa5"*16)
            result.extend(encoded + pack("<q", total) + b"\xa5"*8)
    return source, result


def atomics():
    source, result = bytearray(), bytearray()
    edge = (0, 1, MASK, 1 << 31, MASK >> 1, 2, MASK-1, MASK//3)
    words = random_words(33)
    guard = 0xa5a5a5a5
    for i in range(256):
        if i < 64:
            a, b = divmod(i, 8)
            old, desired, delta = edge[a], edge[b], edge[(a+b) % 8]
        else:
            old, desired, delta = next(words), next(words), next(words)
        compare = old if i % 2 else old ^ 1
        source.extend(pack("<8I", old, compare, desired, delta, *([guard]*4)))
        after = desired if compare == old else old
        result.extend(pack("<8I", (after+delta) & MASK, compare, desired, delta,
                           old, after, after, guard))
    return source, result


def vectors():
    source, result = bytearray(), bytearray()
    edge = (MASK, 1 << 31, MASK >> 1, 1, 0, 2, MASK-1)
    words = random_words(36)
    for n in range(66):
        row = bytearray(b"\xa5"*864)
        for i in range(n):
            a, b = (edge[i], edge[(n+i) % 7]) if i < 7 else (next(words), next(words))
            pack_into("<I", row, 4*i, a)
            pack_into("<I", row, 288+4*i, b)
        source.extend(row)
        for i, ((a,), (b,)) in enumerate(zip(iter_unpack("<I", row[:4*n]),
                                             iter_unpack("<I", row[288:288+4*n]))):
            pack_into("<I", row, 576+4*i, (a*b + b*b) & MASK)
        result.extend(row)
    return source, result


def expected_bytes():
    expected = {}
    data, sums = loops()
    for arch in (ARM, RV):
        for n in (0, 1, 2, 7, 31, 64):
            for stream in ("actual", "expected"):
                expected[f"019-{arch}-{n}/{stream}.bin"] = pack("<Q", 44 + sum(range(n+1)))
        expected[f"024-{arch}/data.bin"] = data
        for stream in ("actual", "expected"):
            expected[f"024-{arch}/{stream}.bin"] = sums
    for number, generator, targets in (
        ("033", atomics, ("x86_64", ARM, RV)),
        ("036", vectors, ("aarch64-128", "riscv64-128", "riscv64-256", "riscv64-512")),
    ):
        source, output = generator()
        expected[number+"/input.bin"] = source
        for name in ("expected", "wasm", *targets):
            expected[f"{number}/{name}.bin"] = output
    return expected


def orders():
    # Assign timestamps to each event and group by the two observed values.
    result = {}
    for w, r in product(range(2), repeat=2):
        outcomes = {}
        for D, F, f, d in permutations(range(4)):
            if (w and D > F) or (r and f > d):
                continue
            order = "".join(x for _, x in sorted(zip((D, F, f, d), "DFfd")))
            outcomes.setdefault(f"{int(F < f)},{int(D < d)}", []).append(order)
        result[f"W{w}R{r}"] = {k:sorted(v) for k,v in outcomes.items()}
    return result


def fragment(data, arch, w, r):
    # Match the displayed instruction words at every offset, including both returns.
    if arch == ARM:
        writer = [0xb9000002, 0x889ffc22 if w else 0xb9000022, 0xd65f03c0]
        reader = [0x88dffc23 if r else 0xb9400023, 0xb9400004, 0xd65f03c0]
    else:
        writer = [0x00c52023] + [0x0310000f]*w + [0x00c5a023, 0x00008067]
        reader = [0x0005a683] + [0x0230000f]*r + [0x00052703, 0x00008067]
    lines = data.decode().split("Disassembly of section .text:\n")[-1].splitlines()
    expected = [f"{0:016x} <writer>:"]
    for i, word in enumerate(writer+reader):
        if i == len(writer):
            expected.append(f"{4*i:016x} <reader>:")
        expected.append(f"{4*i:x}: {word:08x}")
    actual = [" ".join(line.split()[:2]) for line in lines if line.strip()]
    require(expected == actual, f"034 {arch} {w}{r}")


def compare(files, expected, scalar, report):
    for path, value in expected.items():
        require(files[path] == value, path)
    if scalar is not None:
        require(files["043/rust.stdout"] == scalar, "043")
    else:
        require("043/rust.stdout" not in files, "unexpected 043")
    TRACE["check"](json.loads(files["031-results.json"]))
    saved = json.loads(files["034/orders.json"])
    require({mode:{k:sorted(v) for k,v in out.items()} for mode,out in saved.items()} == report,
            "034 orders")
    for arch, w, r in product((ARM, RV), range(2), range(2)):
        fragment(files[f"034/{arch}-{w}{r}.txt"], arch, w, r)
    return {arch: trial(files[f"035/{arch}.txt"].decode()) for arch in ("x86_64", ARM, RV)}


def controls(files, expected, scalar, report):
    TRACE["controls"](json.loads(files["031-results.json"]))
    broken = {path:files[path][:-1] + bytes([files[path][-1] ^ 1]) for path in
              ("019-aarch64-0/actual.bin", "024-riscv64/data.bin", "033/wasm.bin",
               "036/riscv64-512.bin", "043/rust.stdout")}
    broken["034/orders.json"] = b"{}"
    broken["034/riscv64-11.txt"] = files["034/riscv64-11.txt"].replace(b"0310000f", b"00000013")
    broken["035/aarch64.txt"] = files["035/aarch64.txt"].splitlines(keepends=True)[0]
    for path, data in broken.items():
        try:
            compare(files | {path:data}, expected, scalar, report)
        except ValueError:
            continue
        raise ValueError(f"accepted corruption of {path}")
    print(f"controls rejected after ZIP verification: {len(broken)} members, 3 trace mutations")


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("--single", action="store_true", help="046 recovery ZIP only")
    args = parser.parse_args()
    rows = [r for r in json.loads((EVIDENCE/"066-abi.json").read_bytes()) if "abiZIP" in r]
    require(len(rows) == len({r["abiZIP"][0] for r in rows}) == 18, "snapshot")
    require(sum(r["abiZIP"][0] == 17305826776 for r in rows) == 1, "046 recovery")
    if args.single:
        rows = [r for r in rows if r["abiZIP"][0] == 17305826776]
        require(len(rows) == 1, "046")
    expected, report = expected_bytes(), orders()
    scalar = b"".join(b"%d\n" % ((a*b+b*b) & MASK) for a,b in iter_unpack("<II", inputs()))
    totals = {arch:Counter() for arch in ("x86_64", ARM, RV)}
    scalars = 0
    for row in rows:
        files = members(args.archives, row["abiZIP"])
        has_scalar = row["number"] >= 32
        stale = compare(files, expected, scalar if has_scalar else None, report)
        for arch in totals:
            totals[arch].update(stale[arch])
        scalars += has_scalar
        if row["abiZIP"][0] == 17305826776:
            controls(files, expected, scalar, report)
        print(row["run"], row["abiZIP"][0], "019 024 031 033 034 035 036", "043" if has_scalar else "-", "OK")
    print(f"{len(rows)} saved runs, {len(expected)} binary members per run, {scalars} scalar streams")
    for arch, stale in totals.items():
        print("035 archived stale counts", arch, dict(stale))


if __name__ == "__main__":
    main()
