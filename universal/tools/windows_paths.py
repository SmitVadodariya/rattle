#!/usr/bin/env python3
"""Inventory Windows path risks without checking out or executing repository files."""
import argparse
from collections import defaultdict
import json
import os
import re
import subprocess

RESERVED = re.compile(r"^(CON|PRN|AUX|NUL|COM[1-9¹²³]|LPT[1-9¹²³])$", re.I)

def component(name):
    issues = []
    if any(c in '<>:"\\|?*' or ord(c) < 32 for c in name):
        issues.append("forbidden_character")
    if name.endswith((" ", ".")):
        issues.append("trailing_space_or_period")
    if RESERVED.fullmatch(name.split(".", 1)[0].rstrip(" ")):
        issues.append("reserved_device")
    return issues

def scan(paths):
    flagged = {}
    siblings = defaultdict(list)
    for path in paths:
        parent, _, name = path.rpartition("/")
        reasons = component(name)
        if reasons:
            flagged[path] = reasons
        siblings[(parent, name.casefold())].append(path)
    collisions = sorted(sorted(v) for v in siblings.values() if len(v)>1)
    return dict(entries=len(paths), flagged=flagged, casefold_candidates=collisions)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("ref", nargs="?", default="HEAD")
    p.add_argument("--self-test", action="store_true")
    a = p.parse_args()
    if a.self_test:
        assert component("con.rs") == ["reserved_device"]
        assert component("COM¹.h") == ["reserved_device"]
        assert component("CONtext.rs") == []
        assert component("clock.") == ["trailing_space_or_period"]
        assert component("normal") == []
        assert component("a*b") == ["forbidden_character"]
        assert component("a\x01") == ["forbidden_character"]
        assert scan(["a/X", "a/x", "b/x"])["casefold_candidates"] == [["a/X", "a/x"]]
        print("8 path classifier checks passed")
        return
    rev = subprocess.check_output(["git", "rev-parse", "--verify", "--end-of-options", a.ref+"^{commit}"], text=True).strip()
    data = subprocess.check_output(["git","ls-tree","--full-tree","-r","-t","--name-only","-z",rev])
    paths = [os.fsdecode(x) for x in data.split(b"\0") if x]
    print(json.dumps(dict(commit=rev, **scan(paths)), indent=2, sort_keys=True))

if __name__ == "__main__":
    main()
