"""067. Reconcile 058 and 062 selections with completed job logs when available."""
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
KERNEL = json.loads((HERE / "kernel-results.json").read_text())
PLATFORM = json.loads((HERE / "platform.json").read_text())
INDEX = json.loads((HERE.parent / "evidence/067-log-lines.json").read_text())


def require(ok, why):
    if not ok:
        raise ValueError(why)


def check_wire(lines):
    require(len(lines) == 19 and lines[0].startswith("rustc "), "toolchain or length")
    checked = {}
    for start, mode in [(1, "true"), (14, "false")]:
        for i, name in enumerate(("antt_judge", "antt_proved", "wire-probe")):
            key, flag, sha = lines[start+i].split()
            require((key, flag) == (name, mode) and re.fullmatch("[a-f0-9]{64}", sha), name)
            if mode == "true":
                checked[name] = sha
            else:
                require((checked[name] == sha) == (name == "antt_judge"), "build isolation")
    cases = (("empty-type","Some(0)"), ("wrong-body","Some(2)"), ("truncated","None"))
    expected = [f"WIRE {i} {name} ({result}, {result})" for i in range(3) for name,result in cases]
    require(lines[4:13] == expected, "wire result")
    require(lines[13] == "Three fresh kernel pairs agreed", "session count")
    require(lines[17].startswith("the antt-proved crates were built without overflow checks,"), "guard")
    require(lines[18] == "Checked build repeated exactly after isolated refusal test", "repeat")


def reconcile(folder):
    failed = INDEX["failedBuild"]
    require(failed["run"] == 50508911024 and failed["revision"] == "a3e7ed88aeefaa1660edb044681c07c05e51fc1c",
            "failed build")
    require(KERNEL["run"] == 50509077581 and KERNEL["status"] == "success" and
            KERNEL["revision"] == "8d9c857a19454d05d61bdb27347c0177f36988ba", "checked build")
    require(PLATFORM["run"] == 50508606314 and PLATFORM["revision"] == "f21f5373afc1c6857ab337abf91f4be32cc5dc18",
            "platform revision")
    selections = {KERNEL["job"]:KERNEL["selected"], failed["job"]:failed["selected"]}
    selections.update({job:PLATFORM[os] for os,job in PLATFORM["jobs"].items()})
    require(len(selections) == len(INDEX["jobs"]) == 4, "jobs")
    total = 0
    for row in INDEX["jobs"]:
        job = row["job"]
        lines = row["selected"]
        saved = selections.pop(job)
        require(lines == sorted(set(lines)) and lines[0] > 0 and len(lines) == len(saved), "log positions")
        if folder:
            raw = (folder/f"job-{job}.txt").read_text(encoding="utf-8-sig").splitlines()
            for n, expected in zip(lines, saved):
                actual = re.sub(r"^\d{4}-\d\d-\d\dT[0-9:.]+Z ", "", raw[n-1])
                require(actual.strip() == expected.strip(), f"job {job}, line {n}")
        total += len(lines)
    require(total == 75, "log inventory")
    return total


if __name__ == "__main__":
    folder = Path(sys.argv[1]) if len(sys.argv) == 2 else None
    require(len(runpy.run_path(str(HERE / "platform.py"))["verify"](PLATFORM)) == 12, "memory cycles")
    lines = KERNEL["selected"]
    check_wire(lines)
    for i in range(len(lines)):
        bad = lines.copy()
        bad[i] = "missing"
        try:
            check_wire(bad)
        except ValueError:
            continue
        raise RuntimeError(f"missed line {i}")
    for i, value in ((14, "0"*64), (15, lines[2].split()[-1]), (16, lines[3].split()[-1])):
        bad = lines.copy()
        bad[i] = lines[i].rsplit(" ",1)[0] + " " + value
        try:
            check_wire(bad)
        except ValueError:
            continue
        raise RuntimeError(f"missed build mix-up at {i}")
    print("9 wire pairs, overflow refusal and repeat markers, 22 controls rejected")
    print(reconcile(folder), "selected lines", "matched four job logs" if folder else "indexed for four jobs")
