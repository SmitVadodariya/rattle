#!/usr/bin/env python3
"""Verify ordinary source files in an already materialized claim source directory.

Usage: python3 verify_claim_mounts.py /path/to/receipt/source
The pinned claim.sh must have already produced source. This does not build,
evaluate, or create any proof, execute a compiler, or inspect cache directories.
Checks direct source files only, not project JSON, transitive imported projects,
generated checker inputs, or proof caches.
"""
import argparse
import csv
import hashlib
import os
from pathlib import Path, PurePosixPath
import sys

PIN = "3237c1496bb7566637d2bacf51c67d8c984d4e56"
MANIFEST = Path(__file__).resolve().parent / "mounts"
EXPECTED_COPIED = 1317
EXPECTED_BYTES = 11293567
WANTED = "5ea18cda2f5049e5f4e8ad5dcda96008e9dd79a4"

def git_blob(raw):
    return hashlib.sha1(b"blob " + str(len(raw)).encode("ascii") + b"\0" + raw).hexdigest()

def check_bytes(raw, size, sha):
    return len(raw) == size and git_blob(raw) == sha

def source_rows(files):
    found = {}
    expected_header = ["mount", "source", "mode", "source_git_blob", "resolved_source",
        "materialized_git_blob", "materialized_bytes"]
    for file in files:
        reader = csv.DictReader(file, delimiter="\t")
        if reader.fieldnames != expected_header:
            raise ValueError("manifest header changed")
        for row in reader:
            path = row["mount"]
            parts = path.split("/")
            if (any(x in ("", ".", "..") for x in parts)
                    or len(parts) < 3 or parts[1] != "src"
                    or not parts[0].startswith("Rattle-") or path in found
                    or "\\" in path):
                raise ValueError("bad or duplicate mount: " + path)
            sha = row["materialized_git_blob"]
            if len(sha) != 40 or any(c not in "0123456789abcdef" for c in sha):
                raise ValueError("bad Git blob identity")
            size = int(row["materialized_bytes"])
            if size < 0:
                raise ValueError("bad source length")
            found[path] = (size, sha)
    if len(found) != EXPECTED_COPIED or sum(v[0] for v in found.values()) != EXPECTED_BYTES:
        raise ValueError("direct manifest totals changed")
    return found

def prepared_source_set(root, projects):
    result = set()
    for name in sorted(projects):
        directory = root / name / "src"
        if directory.parent.is_symlink() or directory.is_symlink() or not directory.is_dir():
            raise ValueError("missing or non-ordinary source directory: " + name)
        for current, dirs, files in os.walk(directory, followlinks=False):
            for item in dirs + files:
                path = Path(current) / item
                if path.is_symlink():
                    raise ValueError("unexpected symlink in prepared source: " + str(path.relative_to(root)))
            for filename in files:
                p = Path(current) / filename
                if not p.is_file():
                    raise ValueError("unexpected nonregular source: " + str(p.relative_to(root)))
                result.add(p.relative_to(root).as_posix())
    return result

def verify(root, rows):
    rows = dict(rows)
    rows["Claim/src/Wanted.antt"] = (891, WANTED)
    for name, raw in (
        ("Claim/src/Lib.antt", b"pub mod Wanted\npub mod All\n"),
        ("Claim/src/All.antt", b"use Claim.Wanted\n"),
    ):
        rows[name] = (len(raw), git_blob(raw))
    projects = {p.split("/", 1)[0] for p in rows}
    found = prepared_source_set(root, projects)
    if found != rows.keys():
        raise ValueError("source membership differs: missing=%r extra=%r" %
            (sorted(rows.keys() - found)[:8], sorted(found - rows.keys())[:8]))
    for pathname, (size, sha) in rows.items():
        p = root / pathname
        if p.stat().st_size != size or not check_bytes(p.read_bytes(), size, sha):
            raise ValueError("source blob bytes differ: " + pathname)
    return len(rows)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("prepared_root", type=Path)
    ns = parser.parse_args()
    if not ns.prepared_root.is_dir():
        parser.error("the prepared source root does not exist")
    handles = [p.open("r", encoding="utf-8", newline="") for p in sorted(MANIFEST.glob("*.tsv"))]
    try:
        rows = source_rows(handles)
        count = verify(ns.prepared_root.resolve(strict=True), rows)
    finally:
        for handle in handles:
            handle.close()
    print("MATCH", count, "direct source files at", PIN)
    print("Proof/cache verification NOT RUN.")

if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError) as error:
        print("REFUSE:", error, file=sys.stderr)
        sys.exit(1)
