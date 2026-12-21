#!/usr/bin/env python3
"""Embed the original emitted MIR normal forms unchanged; no source retranslation."""
from hashlib import sha256
from pathlib import Path
import sys
from zipfile import ZipFile

archive, template, portable, output = map(Path, sys.argv[1:])
approved_archives = {
    "4bd265cc332d62988d99b6e7e9ed25b93084786865ff54b73a87973efd1887a9",
    "7293e3d6a36db7e140ddb9a95834559fddb307ceda22b9460fae8519903db98e",
}
assert sha256(archive.read_bytes()).hexdigest() in approved_archives
loaded = template.read_bytes()
with ZipFile(archive) as z:
    for case, digest, value in [
        ("branch", "c920cc2d27e2b2d75ec8ea078cd1e4f17a82cf105cb930b8a2d187afb8191519", b"BRANCH_PAYLOAD"),
        ("import_case", "518deef3b6090e01684afde298f33bc9bd7723634771346718de5476719c003f", b"IMPORT_PAYLOAD"),
    ]:
        raw = z.read(f"portable/mir/{case}.antt")
        assert sha256(raw).hexdigest() == digest
        assert loaded.count(value) == 1
        loaded = loaded.replace(value, raw.rstrip(b"\n"))
        (portable / f"{case}.antt").write_bytes(raw)
        (portable / f"{case}.rt").write_bytes(z.read(f"portable/cases/{case}.rt"))
output.write_bytes(loaded)
(portable / "independent-headers.antt").write_bytes(loaded)
