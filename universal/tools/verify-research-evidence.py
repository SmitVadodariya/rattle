#!/usr/bin/env python3
"""Verify pinned, public research evidence without extracting or executing it."""
import hashlib
import json
import re
import subprocess
import sys
import tarfile
from pathlib import Path

MAX_UNPACKED = 128 * 1024 * 1024
SHA256 = re.compile(r"[0-9a-f]{64}")
COMMIT = re.compile(r"[0-9a-f]{40}")
TAG = re.compile(r"research-evidence-(\d+)-(\d+)")


def require(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(name):
    if name.startswith("./"):
        name = name[2:]
    require(not name.startswith("/") and "\\" not in name, f"bad archive path: {name!r}")
    require(all(x not in ("", ".", "..") for x in name.split("/")), f"bad archive path: {name!r}")
    return name


def digest(data):
    return hashlib.sha256(data).hexdigest()


def checksum_rows(data):
    out = {}
    for line in data.decode("utf-8").splitlines():
        match = re.fullmatch(r"([0-9a-f]{64}) [ *](.+)", line)
        require(match is not None, f"bad checksum line: {line!r}")
        value, name = match.groups()
        name = canonical(name)
        require(name not in out, f"duplicate checksum entry: {name}")
        out[name] = value
    require(bool(out), "empty checksum list")
    return out


def validate_asset(path, expected):
    require(path.is_file(), f"missing release asset: {path}")
    require(path.stat().st_size == expected["bytes"] <= MAX_UNPACKED, f"asset size mismatch: {path}")
    require(SHA256.fullmatch(expected["sha256"]) is not None, f"invalid pinned digest: {path}")
    require(digest(path.read_bytes()) == expected["sha256"], f"asset digest mismatch: {path}")


def check_archive(record, base, git, source_cache):
    tag = record["tag"]
    parts = TAG.fullmatch(tag)
    commit = record["commit"]
    require(parts is not None and COMMIT.fullmatch(commit) is not None, "bad release metadata")
    run, attempt = parts.groups()
    directory = base / tag
    original = directory / "evidence.tar.gz"
    sidecar = directory / "evidence.tar.gz.sha256"
    for path in (original, sidecar):
        validate_asset(path, record["assets"][path.name])
    require(
        checksum_rows(sidecar.read_bytes()) == {original.name: record["assets"][original.name]["sha256"]},
        f"{tag}: release checksum disagrees with the pinned tar digest",
    )
    files, metadata = {}, {}
    seen = set()
    size = 0
    with tarfile.open(original, mode="r|gz") as tar:
        for m in tar:
            if m.isdir() and m.name in (".", "./"):
                continue
            name = canonical(m.name)
            require(name not in seen, f"{tag}: duplicate tar path: {name}")
            seen.add(name)
            require(m.isfile() or m.isdir(), f"{tag}: non-regular archive member: {name}")
            if m.isdir():
                continue
            size += m.size
            require(size <= MAX_UNPACKED, f"{tag}: archive exceeds input budget")
            stream = tar.extractfile(m)
            require(stream is not None, f"{tag}: cannot read member: {name}")
            with stream:
                data = stream.read()
            require(len(data) == m.size, f"{tag}: short read: {name}")
            if name in ("manifest.txt", "SHA256SUMS", "source-sha256.txt", "native-status.txt"):
                metadata[name] = data
            if name != "SHA256SUMS":
                files[name] = digest(data)
    archive_format = record["archive_format"]
    if archive_format == "member-checksums":
        require("SHA256SUMS" in metadata, f"{tag}: missing member checksum list")
        require(checksum_rows(metadata["SHA256SUMS"]) == files, f"{tag}: checksum coverage or digest mismatch")
    elif archive_format == "legacy-outer-and-source":
        require("SHA256SUMS" not in metadata, f"{tag}: legacy classification does not match its contents")
    else:
        raise ValueError(f"{tag}: unknown archive format: {archive_format}")
    manifest = metadata["manifest.txt"].decode("utf-8").splitlines()
    for key, value in (("commit", commit), ("run", run), ("attempt", attempt)):
        require([x for x in manifest if x.startswith(key + "=")] == [f"{key}={value}"], f"{tag}: incorrect manifest {key}")
    statuses = [x for x in manifest if x.startswith("status=")]
    require(len(statuses) == 1, f"{tag}: no source job status")
    sources = checksum_rows(metadata["source-sha256.txt"])
    for path, expected in sources.items():
        require(path.startswith("universal/research/"), f"{tag}: source path is out of scope: {path}")
        key = commit, path
        if key not in source_cache:
            source = subprocess.check_output(["git", "-C", str(git), "show", commit + ":" + path])
            source_cache[key] = digest(source)
        require(source_cache[key] == expected, f"{tag}: source digest differs: {path}")
    native = metadata.get("native-status.txt", b"native=unrecorded").decode("utf-8").strip()
    print(f"{tag}: {len(files)} files, {len(sources)} sources, {statuses[0]}, {native}, format={archive_format}", flush=True)


def main():
    if len(sys.argv) not in (4, 5):
        raise SystemExit("usage: verify-research-evidence.py INDEX DOWNLOAD_DIRECTORY RESEARCH_GIT [TAG]")
    index, base, git = map(Path, sys.argv[1:4])
    records = json.loads(index.read_text())["releases"]
    require(len({record["tag"] for record in records}) == len(records), "duplicate index release")
    if len(sys.argv) == 5:
        records = [record for record in records if record["tag"] == sys.argv[4]]
    require(bool(records), "nothing to verify")
    cache = {}
    for record in records:
        check_archive(record, base, git, cache)
    print(f"Verified {len(records)} release(s). No archived executable was run.")


if __name__ == "__main__":
    main()
