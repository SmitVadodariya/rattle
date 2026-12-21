#!/usr/bin/env python3
"""Independent finite oracle for the two original Rattle source programs.

File byte order is entries (2), choose flag=false then flag=true with yes
then no in increasing order, then every input to the identity helper.
The oracle models the source, not compiler operations or an ELF.
"""
from itertools import product
from pathlib import Path
import sys

def expected(entry):
    byte = range(256)
    return (bytes([entry, 19])
        + bytes(yes if flag else no for flag, yes, no in product((False, True),byte,byte))
        + bytes(byte))

if __name__ == "__main__":
    dest = Path(sys.argv[1])
    dest.mkdir(exist_ok=True,parents=True)
    (dest/"original.bin").write_bytes(expected(7))
    # An explicit MIR-only sensitivity check flips the branch entry's bool.
    # The original source/MIR pair isn't claimed to describe this second ELF.
    (dest/"changed.bin").write_bytes(expected(2))
