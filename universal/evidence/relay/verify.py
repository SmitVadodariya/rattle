"""Offline check of the two original 051 archives using herd's actual states."""
import hashlib
import itertools
import json
from pathlib import Path
import runpy
import zipfile

HERE = Path(__file__).resolve().parent
tool = runpy.run_path(str(HERE.parents[1] / "memory/check-relay.py"))
PINS = {
    50504555901: ("4432b82f0003101049805df07f9dcce99861431c",
                  "93c61f0403141f1304f6716d3d08414ef442196f730088648eddc60645c05742"),
    50504877020: ("a1dc93c205618171399913f62cafae478faf5eea",
                  "034f9d1d0fa0245c27b4ef3363083746536bdade3de0a1230e5036e7ae994bbe"),
}


def require(value, reason):
    if not value:
        raise ValueError(reason)


def load(run):
    revision, digest = PINS[run]
    path = HERE / f"memory-models-{run}-1.zip"
    require(hashlib.sha256(path.read_bytes()).hexdigest() == digest, "ZIP digest")
    with zipfile.ZipFile(path) as z:
        require(len(z.namelist()) == len(set(z.namelist())), "duplicate entry")
        files = {k: z.read(k) for k in z.namelist()}
    require(files["mp-herd/revision.txt"].decode().strip() == revision, "revision")
    if run == 50504877020:
        sums = files.pop("SHA256SUMS").decode().splitlines()
        require(sorted(sums) == sorted(hashlib.sha256(v).hexdigest()+"  "+k
                                       for k,v in files.items()), "inventory")
    else:
        require("SHA256SUMS" not in files, "unexpected completed checksum stage")
    return files


def check(files, split_enabled):
    outcomes = {}
    seen = {"relay/results.json"}
    for arch in ("C", "AArch64", "RISCV"):
        for w, r, rmw in itertools.product("01", repeat=3):
            bits = w + r + rmw
            for split in ([False, True] if split_enabled and rmw == "0" else [False]):
                key = ("Split" if split else "") + arch + bits
                observed = []
                paired = None
                for v in (0,1):
                    name, source = tool["litmus"](arch,bits,v,split)
                    base = "relay/" + name
                    seen.update([base+".litmus",base+".txt"])
                    require(files[base+".litmus"] == source.encode(), "program "+name)
                    report = files[base+".txt"].decode()
                    lines = report.splitlines()
                    require(lines[0] == "Test "+name+" Allowed", name)
                    count = int(lines[1].removeprefix("States "))
                    states = lines[2:2+count]
                    require(count == len(set(states)) > 0, "states")
                    require(paired is None or paired == sorted(states), "unequal state spaces")
                    paired = sorted(states)
                    condition = source.splitlines()[-1]
                    require("Condition "+condition in lines, "condition")
                    wanted = condition[8:-1].replace(" /\\ ", "; ") + ";"
                    hit = wanted in states
                    require(hit == tool["possible"](report,name), "witness mismatch")
                    require(lines[2+count] == ("Ok" if hit else "No"), "verdict")
                    if hit:
                        observed.append(v)
                protected = key in {"C111","AArch64110","AArch64111","RISCV110","RISCV111"}
                require(observed == ([1] if protected else [0,1]), key)
                outcomes[key] = observed
    require({k for k in files if k.startswith("relay/")} == seen, "program inventory")
    require(json.loads(files["relay/results.json"]) == outcomes, "summary")
    return outcomes


if __name__ == "__main__":
    before = check(load(50504555901),False)
    files = load(50504877020)
    after = check(files,True)
    require(len(before) == 24 and len(after) == 36, "count")
    require(all(after[k] == v for k,v in before.items()), "changed observations")
    for name in ("RelayC111V0.litmus","RelayC111V0.txt","results.json"):
        bad = files.copy()
        bad["relay/"+name] = b"{}"
        try:
            check(bad,True)
        except ValueError:
            continue
        raise RuntimeError("missed "+name)
    print("Verified 48 initial and 72 follow-up reports, all shared states consistent, 3 corruptions rejected")
