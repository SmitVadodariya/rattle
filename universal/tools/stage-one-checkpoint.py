#!/usr/bin/env python3
"""Package only public-source Stage 1 IR; never restore an AnTT cache."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import subprocess
import sys
import zipfile

LIMIT = 3 * 1024**3
MEMBER_LIMIT = 128 * 1024**2
ARCHIVE_LIMIT = 1024**3
EXPECTED = (76, 2679)
REQUIRED = {"src/Lib.antt", "src/Whole.antt", "src/Every.antt", "statics", "skipped"}
MOD = re.compile(r"src/[A-Za-z0-9_]+\.antt\Z")
STAGE = Path("reference/stage0/stage0.sh")
STEPS = Path("bootstrap/steps.sh")
BEGIN = "# Writes \"104 ∷ 105 ∷\""
END = '"$here/../../bootstrap/assemble.sh" made'

def need(value, message):
    if not value:
        raise ValueError(message)

def derive(stage, steps):
    need(stage.count(BEGIN) == stage.count(END) == 1, "pinned stage0 seams changed")
    call = 'reference/stage0/stage0.sh --unproved'
    need(steps.count(call) == 1, "pinned stages invocation changed")
    pos = stage.index(BEGIN)
    end = stage.index(END)
    need(pos < end, "pinned stage0 seam order changed")
    # Keep upstream prefix, frontend and backend lines intact. In particular
    # assemble and the subsequent skipped/uncompiled checks remain identical.
    generated = (
        stage[:pos] + 'case "${RATTLE_PHASE:?phase not selected}" in\n'
        '  frontend|backend) ;;\n  *) exit 2 ;;\nesac\n'
        'if [[ $RATTLE_PHASE == frontend ]]; then\n'
        + stage[pos:end] + '  test -s src/Whole.antt\n  exit 0\nfi\n'
        + 'test -s src/Whole.antt\n' + stage[end:]
    )
    return generated, steps.replace(call, 'reference/stage0/checkpoint-generated.sh --unproved')

def generate():
    sources = derive(STAGE.read_text(), STEPS.read_text())
    for path, code in zip((STAGE.with_name("checkpoint-generated.sh"), STEPS.with_name("checkpoint-generated.sh")), sources):
        subprocess.run(["bash", "-n"], input=code, text=True, check=True)
        with path.open("x") as target:
            target.write(code)
        path.chmod(0o755)

def safe_path(name):
    return name in {"statics", "skipped"} or MOD.fullmatch(name) is not None

def layout(paths, expected):
    names = set(paths)
    need(len(names) == len(paths) and len(names) < 20000, "duplicate or too many members")
    need(REQUIRED <= names and all(map(safe_path, names)), "invalid checkpoint paths")
    crates = sum(name.startswith("src/Crate_") for name in names)
    mir = sum(re.fullmatch(r"src/Mir[0-9]+\.antt", name) is not None for name in names)
    need((crates, mir) == expected, "wrong frontend module counts: " + str((crates, mir)))
    return crates, mir

def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def identity(path, origin):
    return {
        "format": 1,
        "repository": os.environ["GITHUB_REPOSITORY"],
        "run": os.environ["GITHUB_RUN_ID"],
        "producer_attempt": origin,
        "workflow_commit": os.environ["GITHUB_SHA"],
        "build_identity_sha256": checksum(path),
    }

def pack(work, path, identity_path):
    names = sorted(["statics", "skipped"] + [f"src/{p.name}" for p in (work / "src").iterdir()])
    crates, mir = layout(names, EXPECTED)
    need(not (work / "src").is_symlink(), "invalid source folder")
    records = {}
    total = 0
    with zipfile.ZipFile(path, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=3) as out:
        for name in names:
            p = work / name
            info = p.lstat()
            need(stat.S_ISREG(info.st_mode) and info.st_size <= MEMBER_LIMIT, "invalid generated file: " + name)
            total += info.st_size
            need(total <= LIMIT, "checkpoint exceeds unpacked budget")
            records[name] = {"size": info.st_size, "sha256": checksum(p)}
            out.write(p, name)
        payload = dict(identity(identity_path, os.environ["GITHUB_RUN_ATTEMPT"]), files=records)
        out.writestr("manifest.json", json.dumps(payload, sort_keys=True, separators=(",", ":")))
    need(path.stat().st_size <= ARCHIVE_LIMIT, "checkpoint exceeds transfer budget")
    print(f"Sealed frontend checkpoint: {crates} named crates, {mir} MIR files, {len(names)} members, {total} raw bytes, {path.stat().st_size} stored bytes")

def inspect_checkpoint(z, expected, provenance):
    members = z.infolist()
    need(len(members) < 20000 and len({m.filename for m in members}) == len(members), "duplicate or too many members")
    metadata = z.getinfo("manifest.json")
    need(metadata.file_size <= 4 * 1024**2 and not metadata.is_dir(), "invalid metadata")
    manifest = json.loads(z.read(metadata))
    files = manifest.pop("files")
    need(manifest == provenance and isinstance(files, dict), "checkpoint identity mismatch")
    entries = [m for m in members if m.filename != "manifest.json"]
    layout([m.filename for m in entries], expected)
    need(set(files) == {m.filename for m in entries}, "manifest member mismatch")
    need(sum(m.file_size for m in entries) <= LIMIT, "unpacked checkpoint oversized")
    for m in entries:
        mode = stat.S_IFMT(m.external_attr >> 16)
        rec = files[m.filename]
        need(mode == stat.S_IFREG and 0 <= m.file_size <= MEMBER_LIMIT, "not a bounded regular file")
        need(set(rec) == {"size", "sha256"} and rec["size"] == m.file_size and
             re.fullmatch(r"[0-9a-f]{64}", rec["sha256"]) is not None, "invalid manifest digest")
    return entries, files

def restore(work, path, identity_path, origin, expected_digest):
    need(re.fullmatch(r"[0-9]+", origin) is not None and 0 < int(origin) <= int(os.environ["GITHUB_RUN_ATTEMPT"]), "invalid producer attempt")
    need(path.is_file() and not path.is_symlink() and path.stat().st_size <= ARCHIVE_LIMIT, "invalid checkpoint file")
    need(re.fullmatch(r"[0-9a-f]{64}", expected_digest) is not None and checksum(path) == expected_digest, "checkpoint transport digest mismatch")
    with zipfile.ZipFile(path) as inp:
        entries, files = inspect_checkpoint(inp, EXPECTED, identity(identity_path, origin))
        work.mkdir(parents=True, exist_ok=False)
        (work / "src").mkdir()
        for m in entries:
            p = work / m.filename
            with inp.open(m) as source, p.open("xb") as output:
                shutil.copyfileobj(source, output, 1024 * 1024)
            need(checksum(p) == files[m.filename]["sha256"], "checkpoint content digest mismatch: " + m.filename)
    print(f"Verified same-run checkpoint: {EXPECTED[0]} named crates, {EXPECTED[1]} MIR files, {len(entries)} members; no compiled code or cache restored")

def selftest():
    stage = "#!/bin/bash\n" + BEGIN + '\nprintf test\n' + END + '\nlast_phase\n'
    a, b = derive(stage, "  reference/stage0/stage0.sh --unproved source destination\n")
    subprocess.run(["bash", "-n"], input=a, text=True, check=True)
    need(a.count(END) == 1 and a.endswith(END + "\nlast_phase\n") and
         "checkpoint-generated.sh --unproved" in b, "original compile/check path lost")
    base = sorted(REQUIRED | {"src/Crate_a.antt", "src/Mir0.antt"})
    provenance = {"run": "123", "upstream": "pinned"}
    def trial(adds, mode=stat.S_IFREG, verify=provenance, tamper_member_name=False):
        memory = io.BytesIO()
        with zipfile.ZipFile(memory, "w") as z:
            records = {}
            for name in adds:
                it = zipfile.ZipInfo(name)
                it.external_attr = (mode | 0o644) << 16
                z.writestr(it, b"test")
                records[name] = {"size": 4, "sha256": hashlib.sha256(b"test").hexdigest()}
            if tamper_member_name:
                records["statics"]["size"] = 3
            z.writestr("manifest.json", json.dumps(dict(provenance, files=records)))
        with zipfile.ZipFile(memory) as z:
            inspect_checkpoint(z, (1, 1), verify)
    trial(base)
    for fn in (
        lambda: trial(base + ["../outside"]),
        lambda: trial(base + ["src/bin"]),
        lambda: trial(base[:-1]),
        lambda: trial(base, stat.S_IFLNK),
        lambda: trial(base, verify={"run":"different"}),
        lambda: trial(base, tamper_member_name=True),
    ):
        try:
            fn()
        except ValueError:
            pass
        else:
            raise ValueError("unexpectedly accepted invalid checkpoint")
    print("Checkpoint selftest: positive case and six isolation/integrity negatives passed.")

if __name__ == "__main__":
    command, *args = sys.argv[1:]
    if command == "selftest":
        selftest()
    elif command == "generate":
        generate()
    elif command == "pack":
        pack(*map(Path, args))
    elif command == "restore":
        restore(*map(Path, args[:3]), *args[3:])
    else:
        raise ValueError("unknown checkpoint command")
