"""066. Audit the fixed ABI job snapshot and the original ARM trial counters offline."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import re
import runpy
import sys
import zipfile

HERE = Path(__file__).resolve().parent
EVIDENCE = HERE.parent / "evidence"
MODES = ("W0R0", "W0R1", "W1R0", "W1R1")
AUDIT = runpy.run_path(str(HERE.parent / "tools/audit-releases.py"))
PINS = AUDIT["PINNED"] | AUDIT["ADDITIONAL"]
OUTPUTS = {
    "033": "f154287a13520fba159386ee9c3650100446cde842267e7e70c7588d5a07bf24",
    "036": "63baf04a05616781c63e21063a6611304ccde5e4db8127ea1f15fbe0f07f1094",
}


def require(condition, why):
    if not condition:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def trial(lines):
    rows = lines.splitlines()
    require(len(rows) == 4, "row count")
    stale = Counter()
    for key, row in zip(MODES, rows):
        fields = row.split()
        require(len(fields) == 5 and fields[0] == key, "mode")
        require(all(re.fullmatch("[0-9]+", x) for x in fields[1:]), "counter")
        cells = list(map(int, fields[1:]))
        require(sum(cells) == 1024*128, "trial total")
        stale[key] = cells[2]  # flag 1, data 0
    require(stale["W1R1"] == 0, "stale release/acquire")
    return stale


def inventory(rows, observed):
    require([r["number"] for r in rows] == list(range(1,47)), "run sequence")
    require(len({r["run"] for r in rows}) == 46, "duplicate run")
    history = json.loads((HERE / "target-results.json").read_text())
    expected = dict(s.split() for s in history["history"])
    expected[f"research-evidence-{history['archive']}-1"] = "success"
    releases = {}
    native = {}
    for r in rows:
        run, jobs = r["run"], r["jobs"]
        require(r["attempt"] == 1 and re.fullmatch("[0-9a-f]{40}",r["source"]), "identity")
        states = {k:v[1] for k,v in jobs.items()}
        require(set(states) == ({"abi"} | ({"publish"} if r["number"] >= 8 else set()) |
                                ({"native"} if r["number"] >= 26 else set())), "job set")
        require(states["abi"] in ("success","failure"), "ABI job")
        require(r["result"] == ("failure" if "failure" in states.values() else "success"), "result")
        if "native" in states:
            require(states["native"] == ("success" if states["abi"] == "success" else "skipped"),
                    "native status")
        success = states.get("native") == "success"
        require(("nativeZIP" in r) == ("abiZIP" in r) == success, "paired ZIPs")
        if success:
            native[str(run)] = r
        if "publish" in states:
            require(states["publish"] in ("success","failure"), "publish status")
        if "release" not in r:
            require(states.get("publish") != "success", "missing release")
            continue
        rel = r["release"]
        tag = f"research-evidence-{run}-1"
        require(rel["tag"] == tag and rel["source"] == r["source"], "publication identity")
        assets = rel["assets"]
        size, pin = assets["evidence.tar.gz"]
        require(size > 0 and re.fullmatch("[0-9a-f]{64}",pin), "asset")
        require(tag not in PINS or PINS[tag] == pin, "earlier pin")
        sidecar = (pin+"  evidence.tar.gz\n").encode()
        require(assets["evidence.tar.gz.sha256"] == [len(sidecar),digest(sidecar)], "checksum file")
        releases[tag] = "QUARANTINED" if run in (50475599195,50508504789) else states["abi"]
        if releases[tag] != "success":
            require(r["result"] == "failure" and states["abi"] == "failure", "failed run")
    require(releases == expected and set(PINS) <= set(releases), "release classification")
    require(set(native) == set(observed) and len(native) == 18, "ARM inventory")
    totals = Counter()
    for data in observed.values():
        require(len(data["trials"]) == 5 and data["checks"] > 0, "incomplete job")
        for lines in data["trials"]:
            totals.update(trial(lines))
    require([totals[k] for k in MODES] == [4,12,5,0], "stale observations")
    return native, Counter(releases.values()), totals


def members(folder, receipt):
    identifier, size, pin = receipt
    path = folder / f"{identifier}.zip"
    require(path.stat().st_size == size and digest(path.read_bytes()) == pin, path.name)
    with zipfile.ZipFile(path) as z:
        require(len(set(z.namelist())) == len(z.namelist()), "duplicate")
        return {name:z.read(name) for name in z.namelist()}


def verify_pair(folder, row, evidence):
    abi = members(folder, row["abiZIP"])
    arm = members(folder, row["nativeZIP"])
    sums = abi.pop("SHA256SUMS").decode().splitlines()
    require(sorted(sums) == sorted(f"{digest(v)}  ./{k}" for k,v in abi.items()), "ABI inventory")
    require(abi["manifest.txt"].decode().splitlines()[:4] ==
            ["commit="+row["source"],"run="+str(row["run"]),"attempt=1","status=success"], "ABI source")
    checks = arm["input-checks.txt"].decode().splitlines()
    require(checks == [line[66:]+": OK" for line in sums] and len(checks) == evidence["checks"], "input log")
    cpu = arm["cpu.txt"].decode().splitlines()
    require(cpu[0] == "aarch64" and [s.split(":")[-1].strip() for s in cpu if "Model name" in s]
            == [evidence["cpu"]], "CPU record")
    require(len(arm) == 9, "ARM inventory")
    for name, pin in OUTPUTS.items():
        raw = arm[name+".bin"]
        qemu = "aarch64.bin" if name == "033" else "aarch64-128.bin"
        require(digest(raw) == pin and raw == abi[name+"/expected.bin"] == abi[name+"/"+qemu], name)
    model = json.loads(abi["034/orders.json"])
    for mode in MODES:
        allowed = {"0,0","0,1","1,0","1,1"}
        if mode == "W1R1":
            allowed.remove("1,0")
        require(set(model[mode]) == allowed, "model")
    for i, lines in enumerate(evidence["trials"], 1):
        require(lines.encode() == arm[f"035-{i}.txt"], "trial bytes")
    return len(sums)


def controls(rows, observed):
    for index in range(6):
        bad, events = deepcopy(rows), deepcopy(observed)
        last = events[str(bad[-1]["run"])]["trials"]
        if index == 0:
            bad.pop()
        elif index == 1:
            bad[-1]["release"]["source"] = "0"*40
        elif index == 2:
            bad[-1]["release"]["assets"]["evidence.tar.gz"][1] = "0"*64
        elif index == 3:
            bad[-2]["jobs"]["native"][1] = "success"
        elif index == 4:
            last.pop()
        else:
            last[0] = "\n".join(last[0].splitlines()[:3] + ["W1R1 131071 0 1 0"])
        try:
            inventory(bad, events)
        except ValueError:
            continue
        raise RuntimeError(f"control {index} survived")


if __name__ == "__main__":
    rows = json.loads((EVIDENCE / "066-abi.json").read_text())
    observed = json.loads((EVIDENCE / "066-native.json").read_text())
    native, releases, totals = inventory(rows, observed)
    controls(rows, observed)
    print(len(rows), "ABI runs,", len(PINS), "earlier pins,", dict(releases))
    print(len(native), "ARM jobs, 90 trials, stale", dict(totals), "6 controls rejected")
    if len(sys.argv) == 2:
        count = sum(verify_pair(Path(sys.argv[1]),row,observed[k]) for k,row in native.items())
        print("36 original ZIPs verified,", count, "ABI members checked against native input logs")
