"""Verify only the Win32-safe real mathlib Con transformation against pinned Git blobs."""
from __future__ import annotations
from pathlib import Path
from subprocess import check_output
import hashlib

parent = "7743a8259596006566c379d9417a321f100b3e6f"
names = "antt/mathlib/third_party/mathlib/src/Names.antt"
con = "antt/mathlib/third_party/mathlib/src/Names/Con.antt"
def blob(ref, path):
    return check_output(["git", "show", ref + ":" + path])
def ident(payload):
    return hashlib.sha1(b"blob " + str(len(payload)).encode() + b"\0" + payload).hexdigest()

original, body = blob(parent, names), blob(parent, con)
assert ident(original) == "8dccf2dfe5ca7b44da27db8a589aaa7f01576c60"
assert ident(body) == "decbbdc297cf43fa4b9ae85b0c9f3ff61d446163"
assert b"pub mod Quotient where" in body and b"pub ruleset simps =" in body
old = b"pub mod Con\n"
assert original.splitlines(keepends=True).count(old) == 1
replacement = b"mod PortableCon\npub use mathlib.Names.PortableCon as Con\n"
actual = Path(names).read_bytes()
assert actual == original.replace(old, replacement, 1)
assert actual.replace(replacement, old, 1) == original
assert Path(names[:-5]+"/PortableCon.antt").read_bytes() == body
assert not Path(con).exists()
print("Original module payload, all other Names bytes, and the public logical name are preserved.")
print("candidate names SHA256:", hashlib.sha256(actual).hexdigest())
