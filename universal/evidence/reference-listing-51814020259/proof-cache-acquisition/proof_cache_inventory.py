#!/usr/bin/env python3
"""Enumerate *candidate* verified-program cache paths without building or checking a compiler.

Pinned reference: rattle/bootstrap/recheck/caches.sh at 3237c1496bb7566637d2bacf51c67d8c984d4e56.
Input: original-restored-inputs-51851501386.zip from this fork's restored-inputs evidence.
Usage: python3 proof_cache_inventory.py INPUT.zip > inventory.json
No subprocess, extraction, network, filesystem crawl, parsing or execution of compiler artifacts.
"""
import argparse
import hashlib
import io
import json
from pathlib import Path
import re
import zipfile

SOURCE = "3237c1496bb7566637d2bacf51c67d8c984d4e56"
RECEIPT_SHA = "121e0dccfbbbc7d66987f3f5efcafbad9da177fb0bca681bf5e7a09236e5d61e"
INPUT_SIZE = 179961

def inventory(blob):
    if len(blob) != INPUT_SIZE or hashlib.sha256(blob).hexdigest() != RECEIPT_SHA:
        raise ValueError("wrong archived input receipt")
    with zipfile.ZipFile(io.BytesIO(blob)) as archive:
        bad = archive.testzip()
        if bad is not None:
            raise ValueError("ZIP CRC mismatch: " + bad)
        receipt = json.loads(archive.read("readback.json"))
        crates = json.loads(archive.read("crate-closures.json"))["verified"]
    if (receipt["source_pin"] != SOURCE or len(crates) != 190
            or crates[-1]["label"] != "compiler/cli/verified"):
        raise ValueError("unexpected verified closure")
    seen, seen_paths, entries = set(), set(), []
    for item in crates:
        label, name = item["label"], item["name"]
        if not re.fullmatch(r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*(?::[A-Za-z0-9_-]+)?", label):
            raise ValueError("invalid crate label")
        folder, sep, target = label.partition(":")
        if name != (target if sep else folder.rsplit("/", 1)[-1]):
            raise ValueError("crate target differs from pinned name() rule")
        if name in seen or not set(item["deps"]) <= seen:
            raise ValueError("duplicate crate name or non-postorder dependency")
        seen.add(name)
        steps = ["contracts", "theorem"]
        if not label.startswith("library/"):
            steps.append("typing")
        steps.append("verdict")
        paths = [f"{folder}/{name}.{step}.cache" for step in steps]
        if seen_paths.intersection(paths):
            raise ValueError("duplicate candidate path")
        seen_paths.update(paths)
        entries.append({"crate": label, "eligible_if_directory_exists": paths})
    return {"source": SOURCE, "receipt_sha256": RECEIPT_SHA,
            "kind": "static acquisition inventory, not observed cache contents",
            "root": "relative to BIN (bazel-bin by default)",
            "logic_prefix": ["bazel/checked_linux_logic", "compiler/*logic"],
            "logic_prefix_note": "Glob and ls ordering depend on actual pinned build output; capture the original stdout verbatim.",
            "crate_count": len(entries), "candidate_directory_count": len(seen_paths),
            "actual_cache_selection_observed": False, "proof_checked": False,
            "crates_in_upstream_order": entries}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("receipt", type=Path)
    args = parser.parse_args()
    with args.receipt.open("rb") as f:
        blob = f.read(INPUT_SIZE + 1)
    print(json.dumps(inventory(blob), ensure_ascii=True, indent=2))

if __name__ == "__main__":
    main()
