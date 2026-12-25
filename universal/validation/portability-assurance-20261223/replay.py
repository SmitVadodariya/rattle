#!/usr/bin/env python3
"""Reconstruct the 10 Linux project inputs from the recorded Git commit and evidence, then recheck."""
from pathlib import Path, PurePosixPath
import argparse, hashlib, json, os, re, subprocess, sys, zipfile

HERE = Path(__file__).resolve().parent
PIN = "0cc1c6e5dd5f5d5f000fd465bf9b263d3626aaaa"
BINARY = "281a1e1d153140bac0aa83e21c11ca1cb2f87d6332b3834584bd68cf930c3c2e"
PATTERN = r"(\d+) libraries checked together: (\d+) module\(s\), (\d+) declaration\(s\) admitted, (\d+) not"
a = argparse.ArgumentParser(description=__doc__)
a.add_argument("--repo", type=Path, required=True, help="Git checkout containing the pinned commit and its objects")
a.add_argument("--checker", type=Path, required=True)
a.add_argument("--work", type=Path, required=True, help="A NEW directory; existing files will not be changed.")
a.add_argument("--only", help="One project, such as linux/table; default: all 10")
a.add_argument("--prepare-only", action="store_true")
a.add_argument("--allow-rebuilt-checker", action="store_true", help="Permit a different binary and mark its identity explicitly")
args = a.parse_args()
def sha(data): return hashlib.sha256(data).hexdigest()
exe = args.checker.resolve()
actual_binary = sha(exe.read_bytes())
if actual_binary != BINARY and not args.allow_rebuilt_checker: raise SystemExit("Different checker; compare its provenance before explicitly permitting a rebuild.")
work = args.work.resolve()
work.mkdir(parents=True, exist_ok=False)
tree = work / "src"
observed = work / "observed"
observed.mkdir()
archive = HERE / "evidence.zip"
expected_archive = (HERE / "SHA256SUMS").read_text().splitlines()
if f"{sha(archive.read_bytes())}  evidence.zip" not in expected_archive: raise SystemExit("Archive checksum mismatch")
with zipfile.ZipFile(archive) as z:
    meta = json.loads(z.read("logic/replay-input-map.json"))
    tests = json.loads(z.read("logic/projects/results.json"))
    canonical = {name: meta["materialized_file_aliases"].get(name,name) for name in meta["files"]}
    sources = sorted(set(x for x in canonical.values() if not x.startswith("rattle/build/call-table/src/")))
    proc = subprocess.Popen(["git","-C",str(args.repo.resolve()),"cat-file","--batch"], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
    data = {}
    try:
        for name in sources:
            proc.stdin.write((PIN+":"+name+"\n").encode()); proc.stdin.flush()
            header = proc.stdout.readline().rstrip(b"\n").split()
            if len(header)!=3 or header[1]!=b"blob": raise ValueError(f"Missing pinned blob {name}")
            content=proc.stdout.read(int(header[2]))
            if proc.stdout.read(1)!=b"\n": raise ValueError("Incomplete Git stream")
            data[name]=content
    finally:
        proc.stdin.close(); proc.stdout.close(); rc=proc.wait()
        if rc: raise ValueError(f"Git object reader failed: {rc}")
    for name, checksum in meta["files"].items():
        p=PurePosixPath(name)
        if p.is_absolute() or ".." in p.parts or str(p)!=name: raise ValueError("Unsafe input path")
        c=canonical[name]; prefix="rattle/build/call-table/src/"
        content=z.read("generator/src/"+c[len(prefix):]) if c.startswith(prefix) else data[c]
        if sha(content)!=checksum: raise ValueError(f"Input differs: {name}")
        f=tree/p; f.parent.mkdir(parents=True,exist_ok=True); f.write_bytes(content)
    for name,rel in meta["replay_links"].items():
        f=tree/name; dest=(f.parent/rel).resolve()
        if not dest.is_relative_to(tree) or not dest.is_dir(): raise ValueError("Invalid project link")
        f.parent.mkdir(parents=True,exist_ok=True); f.symlink_to(rel,target_is_directory=True)
if args.only and args.only not in meta["entry_projects"]: raise ValueError("Unknown project")
print(f"{len(meta['files'])} verified paths; checker {actual_binary}.",flush=True)
if args.prepare_only: sys.exit(0)
for t in tests:
    tag=t["project"].removeprefix("logic/").removesuffix("/antt-project.json")
    if args.only and tag!=args.only: continue
    prefix=observed/tag.replace("/","--"); out=prefix.with_suffix(".stdout"); err=prefix.with_suffix(".stderr")
    with out.open("wb") as o,err.open("wb") as e:
        status=subprocess.run([str(exe),*t["arguments"][1:]], cwd=tree/"rattle", env=dict(os.environ,ANTT_CACHE_DIR=str(work/"cache")),stdout=o,stderr=e).returncode
    receipt=re.findall(PATTERN,out.read_text(errors="replace")+err.read_text(errors="replace"))
    expected=re.findall(PATTERN,t["summary"])
    if status!=0 or not receipt or receipt[-1]!=expected[-1]: raise SystemExit(f"{tag}: unexpected outcome (exit {status}); see {prefix}")
    print(f"{tag}: {receipt[-1]}",flush=True)
