#!/usr/bin/env python3
"""Re-use the pinned upstream front-end driver; do not enter the proof/backend."""
import hashlib
from pathlib import Path
import sys

source, tail, output = map(Path, sys.argv[1:])
data = source.read_bytes()
assert hashlib.sha256(data).hexdigest() == "8dc10e71c3414fc09e990b6f8d30c7ad57c9c18fa9c396a7c2404abe4af4d352"
text = data.decode("utf-8")
front, sep, _ = text.partition("# MIR, in batches of items.\n")
assert sep
before, sep, after = front.partition("# The backend's proof comes first, so that a broken one doesn't wait for the front end.\n")
assert sep
proof, sep, resume = after.partition("# Writes ")
assert sep and proof.count('proof/src/Theorem.antt') == 1 and proof.count('exit 1') == 1
output.write_text(before + sep + resume + tail.read_text())
