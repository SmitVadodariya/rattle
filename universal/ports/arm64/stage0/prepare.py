#!/usr/bin/env python3
"""Prepare a differential receipt using the actual upstream reference parser."""
import hashlib
from pathlib import Path
import sys

files = [
    "reference/tests/programs/names/patterns.rt",
    "reference/tests/programs/operators/division_and_bits.rt",
    "reference/tests/programs/typing/inference.rt",
]
cases = [(name, Path(name).read_bytes()) for name in files]
# Remove the required function-closing brace from one exact source, and
# independently exercise a malformed function header.
name, good = cases[2]
clean = good.rstrip()
assert clean.endswith(b"}")
cases.append((name + ":truncated", clean[:-1]))
cases.append(("malformed-header", b"fn broken( -> u8 {"))

prefix = """from Prim.Native.String use String, ◌++◌
from RattleReference.Names.Declarations use parse_items
from RattleReference.Prelude use Text, [], accepted, refused, ◌∷◌

abbrev classify : Text → String
classify source =
    elim (parse_items source tt) [
      | accepted _ ↦ "accept"
      | refused _ ↦ "reject"
    ]

"""
parts = []
receipt = []
for i, (label, sample) in enumerate(cases):
    source = ", ".join(map(str, sample))
    parts.append(f"abbrev input{i} : Text\ninput{i} = [ {source} ]\n")
    receipt.append(f"{hashlib.sha256(sample).hexdigest()}  {label}\n")
verdict = ' ++ ("," ++ '.join(f"classify input{i}" for i in range(len(cases))) + (")" * (len(cases) - 1))
Path(sys.argv[1]).write_text(prefix + "\n".join(parts) + "\nabbrev pub verdict : String\nverdict = " + verdict + "\n")
Path(sys.argv[2]).write_text("".join(receipt))
