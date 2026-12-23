#!/usr/bin/env python3
"""Check the raw files of a focused Rust libtest evidence directory, offline.
Usage: python check_exact_rust_evidence.py RECEIPTS [--binary ORIGINAL_ELF]
This checks internal consistency, not authorship or a full test-suite verdict.
"""
import argparse
import hashlib
import json
import re
import sys
from pathlib import Path

class InvalidReceipt(ValueError):
    pass

def need(ok, text):
    if not ok:
        raise InvalidReceipt(text)

def verify(root, binary=None):
    root = Path(root).resolve()
    def located(relative):
        p = (root / relative).resolve()
        need(p.is_relative_to(root) and p != root, f"invalid evidence path: {relative}")
        return p
    def j(name):
        return json.loads(located(name).read_text(encoding="utf-8"))
    def sh(path):
        with Path(path).open("rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest()
    def zero(name):
        rc = j(name + ".status.json").get("exit")
        need(type(rc) is int and rc == 0, f"{name}: nonzero/missing exit")
    inputs, outcomes, identity = j("test-inputs.json"), j("outcomes.json"), j("binary.json")
    need(isinstance(inputs, dict) and inputs and set(inputs) == set(outcomes), "missing or extra selectors")
    need(re.fullmatch(r"[0-9a-f]{64}", identity["sha256"]), "invalid binary digest")
    need(isinstance(identity["bytes"], int) and identity["bytes"] > 0, "invalid binary length")
    zero("build"); zero("roster")
    roster_argv = j("roster.argv.json")
    need(len(roster_argv) == 2 and roster_argv[1] == "--list", "roster did not use --list")
    exe = roster_argv[0]
    need(Path(exe).name == identity["name"], "roster executable identity mismatch")
    if binary is not None:
        b = Path(binary)
        need(b.stat().st_size == identity["bytes"] and sh(b) == identity["sha256"], "binary differs")
    listed = located("roster.stdout").read_text(encoding="utf-8").splitlines()
    seen = set()
    for n in sorted(inputs):
        need(listed.count(n + ": test") == 1, f"{n}: absent/duplicate in actual roster")
        src = inputs[n]; prefix = "antt/"
        need(src["original_path"].startswith(prefix), f"{n}: input not in antt")
        f = located(Path("inputs") / src["original_path"][len(prefix):])
        need(f.is_relative_to(located("inputs")), f"{n}: invalid input path")
        need(sh(f) == src["source_sha256"], f"{n}: wrong original source")
        o = outcomes[n]; log = o["log"]
        need(re.fullmatch(r"case-[0-9]+\.stdout",log) and log not in seen, f"{n}: aliased or invalid stdout file")
        seen.add(log)
        k=log[:-len(".stdout")]; zero(k)
        need(type(o.get('exit')) is int and o["exit"] == 0 and o.get("verdict") == "passed", f"{n}: no passing outcome")
        need(j(k+".argv.json") == [exe, n, "--exact", "--test-threads=1"], f"{n}: wrong binary or invocation")
        stdout=located(log).read_text(encoding="utf-8").splitlines()
        lines=[line for line in stdout if line.startswith("test ") and not line.startswith("test result:")]
        need(lines == [f"test {n} ... ok"], f"{n}: no single exact named pass")
        summaries=[s for s in stdout if s.startswith("test result:")]
        need(len(summaries) == 1 and re.fullmatch(r"test result: ok\. 1 passed; 0 failed; 0 ignored; 0 measured; \d+ filtered out; finished in [0-9.]+s", summaries[0]), f"{n}: summary did not run exactly one test")
    return {"verified_exact_passes":len(seen),"binary_rehashed":binary is not None,"scope":"focused cases only"}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("receipts",type=Path);p.add_argument("--binary",type=Path)
    a=p.parse_args()
    try: print(json.dumps(verify(a.receipts,a.binary),sort_keys=True))
    except (OSError, ValueError, KeyError, TypeError, IndexError) as err:
        print(f"Invalid receipt: {err}",file=sys.stderr);return 1
    return 0
if __name__=="__main__":
    raise SystemExit(main())
