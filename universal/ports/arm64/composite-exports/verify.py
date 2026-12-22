"""Verify a combined K2/P1 ABI bundle on a native AArch64 Linux runner."""
import hashlib
import json
import platform
import random
import shlex
import subprocess
import sys
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
ARM = HERE.parent
OUT = Path("bundle-evidence").resolve()
SPECS = (
    ("array", "checked-array-native", "k2-retained-inputs.zip", "index.mir.txt",
     "c52cd9b9d65c82bc12d585963aa4ca22691a9d7dbd62edc9f08fe0f34efaccca",
     "6a354624784cacc642b177dddc65717888a9ceda596f1c8f8c87adbf5340d293"),
    ("record", "p1-record-loop-native", "p1-stage5-original.zip", "compose.mir.txt",
     "ecba5ca4e7c8b610bd5bed8828f72ee52ec5d2adc766a7480eff6dcdfd72e6a8",
     "977324cba99f5496b7b6511bd1f29daa43a1b918761c5f11e1dbbbba0a96d67a"))
B = (0x10203040, 0x11335577, 0x77aa55cc, 0x01234567, 0x55667700, 0xa5a5a5a5, 0xe6e6ccbb)
def h(obj): return hashlib.sha256(obj).hexdigest()
def need(ok, label):
    if not ok: raise ValueError(label)
def run(name, args, rc=0, stdin=b""):
    args = list(map(str, args))
    p = OUT / "commands" / name
    p.with_suffix(".command").write_text(shlex.join(args) + "\n")
    p.with_suffix(".stdin").write_bytes(stdin)
    r = subprocess.run(args, input=stdin, capture_output=True, timeout=50)
    p.with_suffix(".stdout").write_bytes(r.stdout)
    p.with_suffix(".stderr").write_bytes(r.stderr)
    p.with_suffix(".exit").write_text(str(r.returncode) + "\n")
    need(r.returncode == rc, f"{name}: expected exit {rc}, got {r.returncode}: {r.stderr[-800:]!r}")
    return r
def main():
    (OUT / "commands").mkdir(parents=True, exist_ok=True)
    need(platform.machine() == "aarch64" and platform.system() == "Linux", "native AArch64 Linux runner required")
    run("uname", ["uname", "-a"])
    need(run("compiler", ["cc", "-dumpmachine"]).stdout.strip() == b"aarch64-linux-gnu", "unexpected compiler target")
    run("cc-version", ["cc", "--version"])
    source_sha = run("git", ["git", "rev-parse", "HEAD"]).stdout.decode().strip()
    layouts = {}
    paths = []
    for key, directory, archive, member, archive_sha, member_sha in SPECS:
        archive = ARM / directory / archive
        need(h(archive.read_bytes()) == archive_sha, key+" archive mismatch")
        with ZipFile(archive) as z:
            need(z.testzip() is None, key + " archive integrity failure")
            need(z.read("expected.txt") == z.read("native-x64.txt") == z.read("interpret.stdout"), "original witnesses disagree")
            raw = z.read(member)
        need(h(raw) == member_sha, key+" typed witness mismatch")
        path = OUT / member
        path.write_bytes(raw); paths.append(path)
        exe = OUT / ("geo-" + key)
        run("geo-build-"+key, ["cc", "-O2", ARM/directory/"geometry.c", "-o", exe])
        layouts[key] = json.loads(run("geo-run-"+key, [exe]).stdout)
    geo = OUT/"geometry.json"; geo.write_text(json.dumps(layouts, sort_keys=True)+"\n")
    def emit(name, output, inputs, geometry=geo, rc=0):
        return run(name, [sys.executable, HERE/"bundle.py", geometry, output, *inputs], rc)
    asm = OUT/"bundle.S"; rev = OUT/"reversed.S"
    emit("emit", asm, paths); emit("reverse", rev, paths[::-1])
    need(asm.read_bytes() == rev.read_bytes(), "input order changed assembly")
    bad = OUT/"malformed-second.mir.txt"; bad.write_bytes(paths[1].read_bytes()+b"unused\n")
    wrong = OUT/"wrong-shape.mir.txt"; wrong.write_bytes(b"entry=other\n")
    rejected = OUT/"rejected.S"
    wrong_geo = OUT/"wrong-geometry.json"
    g2 = json.loads(geo.read_text()); g2["record"]["pointer"] = [4,4]
    wrong_geo.write_text(json.dumps(g2)+"\n")
    for name, inputs, g, why in [
        ("duplicate", [paths[0],paths[0]], geo, b"duplicate export"),
        ("trailing-body", [paths[0],bad], geo, b"schema"),
        ("unknown-header", [paths[0], wrong], geo, b"unsupported typed header"),
        ("wrong-geometry", paths, wrong_geo, b"geometry")]:
        r = emit(name, rejected, inputs, g, 2)
        need(not rejected.exists() and why in r.stderr, name+" did not refuse before output")
    saved = asm.read_bytes()
    need(b"exists" in emit("no-clobber", asm, paths, geo, 2).stderr and saved == asm.read_bytes(), "existing bundle changed")
    obj = OUT/"bundle.o"; exe = OUT/"consumer"
    run("assemble", ["cc", "-c", asm, "-o", obj])
    syms = run("exports", ["nm", "-g", "--defined-only", obj]).stdout.decode().splitlines()
    need(sorted(x.split()[1:] for x in syms) == [["T","rattle_checked_array"],["T","rattle_composed"]], "unexpected public symbols")
    run("link", ["cc", "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror", HERE/"abi.c", obj,"-o", exe])
    need(b"AArch64" in run("elf", ["readelf", "-h", exe]).stdout, "not an AArch64 ELF")
    bias = B
    def arr(j, a): return ((a^bias[j]) & 0x7fffffff) if j < 7 else 0xffffffff
    def rec(a,b): return ((a^b) & 0x7fffffff) ^ 5 ^ b
    indices = [*range(9),2**32,2**32+6,2**63,2**64-1]
    edges = [0,1,0x7fffffff,0x80000000,0xffffffff,0x55aa55aa]
    tests = [(j,a,b) for j in indices for a in edges for b in edges]
    rng = random.Random(20261222)
    tests += [(rng.choice(indices),rng.getrandbits(32),rng.getrandbits(32)) for _ in range(2048)]
    inputs = "".join(f"{j} {a} {b}\n" for j,a,b in tests).encode()
    golden = "".join(f"{arr(j,a)} {rec(arr(j,a),b)} {arr(j,rec(b,a))}\n" for j,a,b in tests).encode()
    (OUT/"oracle.txt").write_bytes(golden)
    actual = run("native", [exe], stdin=inputs)
    need(actual.stderr == b"" and actual.stdout == golden, "native ABI combination differs from independent oracle")
    receipt = {"source_commit":source_sha, "native":platform.machine(), "cases":len(tests),
               "fields":len(tests)*3, "negative_controls":5, "byte_identical_reordered_export":True,
               "stdin_sha256":h(inputs), "expected_sha256":h(golden),"actual_sha256":h(actual.stdout),
               "elf_sha256":h(exe.read_bytes()),"bundle_sha256":h(saved),
               "scope":"two typed export families; host C composes their results, not Rattle-generated interprocedural code"}
    (OUT/"result.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps(receipt,sort_keys=True))
if __name__ == "__main__": main()
