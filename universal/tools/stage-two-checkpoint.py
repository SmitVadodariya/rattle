#!/usr/bin/env python3
"""Transport trusted public bootstrap outputs; never restore a checker cache."""
import hashlib
import io
import json
import os
from pathlib import Path
import re
import shutil
import stat
import sys
import zipfile

LIMIT = 2 * 1024**3
FILE_LIMIT = 256 * 1024**2
ARCHIVE_LIMIT = 512 * 1024**2
NAME = re.compile(r"(?:[A-Za-z0-9_][A-Za-z0-9_-]*\.(?:interface|codegen-interface|object)|antt\.shims|rattle\.imports)\Z")

def require(ok, why):
    if not ok:
        raise ValueError(why)

def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def scope(kind):
    return {"repo": os.environ["GITHUB_REPOSITORY"], "run": os.environ["GITHUB_RUN_ID"],
            "commit": os.environ["GITHUB_SHA"], "kind": kind, "version": 1}

def names_ok(paths):
    return 0 < len(paths) < 1000 and len(set(paths)) == len(paths) and all(NAME.fullmatch(p) for p in paths)

STAGE_ONE_PATHS = {
    "stage1/bootstrap",
    "compiler/backend/abi/tables/listings/src/lib.rt",
    "compiler/proving/logic-hashes/src/lib.rt",
    "compiler/cli/source-hash/src/lib.rt",
}

def unpack_previous(outer, build):
    require(outer.is_file() and not outer.is_symlink() and 0 < outer.stat().st_size <= 64 * 1024**2, "invalid prior artifact")
    with zipfile.ZipFile(outer) as z:
        items = z.infolist()
        require(len(items) == 4 and set(z.namelist()) == STAGE_ONE_PATHS, "unexpected previous artifact layout")
        for entry in items:
            require(0 < entry.file_size <= FILE_LIMIT, "unexpected previous artifact member size")
            dest = build / entry.filename
            dest.parent.mkdir(parents=True, exist_ok=True)
            with z.open(entry) as stream, dest.open("xb") as output:
                shutil.copyfileobj(stream, output, 1024 * 1024)

def pack(root, target, kind, paths):
    require(names_ok(paths), "unapproved build output names")
    size = 0
    records = {}
    with zipfile.ZipFile(target, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=3) as z:
        for name in sorted(paths):
            source = root / name
            info = source.lstat()
            require(stat.S_ISREG(info.st_mode) and info.st_size <= FILE_LIMIT, "not a bounded plain output: " + name)
            size += info.st_size
            require(size <= LIMIT, "raw checkpoint limit")
            records[name] = digest(source)
            z.write(source, name)
        z.writestr("manifest.json", json.dumps(dict(scope(kind), files=records), sort_keys=True))
    require(target.stat().st_size <= ARCHIVE_LIMIT, "checkpoint transfer limit")
    print(f"Sealed {kind}: {len(paths)} build outputs / {size} raw bytes; no caches or credentials.")

def check(z, kind, paths):
    require(names_ok(paths), "unapproved expected names")
    require(len(z.infolist()) == len(paths) + 1 and set(z.namelist()) == {"manifest.json", *paths}, "wrong archive members")
    require(z.getinfo("manifest.json").file_size <= 128 * 1024, "manifest size")
    manifest = json.loads(z.read("manifest.json"))
    files = manifest.pop("files")
    require(manifest == scope(kind) and set(files) == set(paths), "checkpoint provenance mismatch")
    require(sum(z.getinfo(p).file_size for p in paths) <= LIMIT, "raw checkpoint limit")
    for p in paths:
        item = z.getinfo(p)
        require(item.file_size <= FILE_LIMIT and stat.S_IFMT(item.external_attr >> 16) == stat.S_IFREG, "not a bounded plain output")
        require(re.fullmatch(r"[0-9a-f]{64}", files[p]), "invalid member digest")
    return files

def restore(root, bundle, kind, digest_expected, paths):
    require(bundle.is_file() and not bundle.is_symlink() and bundle.stat().st_size <= ARCHIVE_LIMIT, "invalid file")
    require(re.fullmatch(r"[0-9a-f]{64}", digest_expected) and digest(bundle) == digest_expected, "wrong build-output archive digest")
    require(root.is_dir() and not root.is_symlink() and not any(root.iterdir()), "restore requires an empty work directory")
    with zipfile.ZipFile(bundle) as z:
        files = check(z, kind, paths)
        for p in paths:
            dest = root / p
            with z.open(p) as f, dest.open("xb") as out:
                shutil.copyfileobj(f, out, 1024 * 1024)
            require(digest(dest) == files[p], "changed checkpoint data")
    print(f"Verified {len(paths)} same-workflow build outputs for {kind}.")

def selftest():
    os.environ.setdefault("GITHUB_REPOSITORY", "test/test")
    os.environ.setdefault("GITHUB_RUN_ID", "123")
    os.environ.setdefault("GITHUB_SHA", "test")
    accepted = ["core.interface", "core.codegen-interface", "core.object"]
    def trial(kind="part-one", wrong=False, mode=stat.S_IFREG, expect=accepted):
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w") as data:
            files = {}
            for p in accepted:
                i = zipfile.ZipInfo(p)
                i.external_attr = (mode | 0o644) << 16
                data.writestr(i, b"public test bytes")
                files[p] = hashlib.sha256(b"public test bytes").hexdigest()
            metadata = dict(scope("wrong" if wrong else "part-one"), files=files)
            data.writestr("manifest.json", json.dumps(metadata))
        with zipfile.ZipFile(buf) as inp:
            check(inp, kind, expect)
    trial()
    for job in [lambda: trial(wrong=True), lambda: trial(mode=stat.S_IFLNK),
                lambda: trial(expect=["../core.object"]), lambda: trial(expect=accepted[:-1])]:
        try:
            job()
        except ValueError:
            continue
        raise ValueError("invalid checkpoint accepted")
    print("Stage 2 transport self-test: positive and four negative cases passed.")

if __name__ == "__main__":
    command, *args = sys.argv[1:]
    if command == "unpack-previous":
        unpack_previous(*map(Path, args))
    elif command == "pack":
        pack(Path(args[0]), Path(args[1]), args[2], args[3:])
    elif command == "restore":
        restore(Path(args[0]), Path(args[1]), args[2], args[3], args[4:])
    elif command == "selftest":
        selftest()
    else:
        raise ValueError("unknown command")
