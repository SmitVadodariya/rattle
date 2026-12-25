#!/usr/bin/env python3
"""Verify this specific 26,331,515-byte prerequisite artifact without executing its contents."""
import argparse
import hashlib
import json
import struct
import zipfile
from pathlib import Path

RUN = "51814020259"
PIN = "3237c1496bb7566637d2bacf51c67d8c984d4e56"
ZIP_SHA = "7e4f461968110c4f51e18db7f11852c17668647e93156459d82ae1c2efd8912a"
MEMBERS = {
  "checkpoint.txt": [
    153,
    "bbca7a1ec4d19c7e6429621ed271acabd664ccc96af03fc86c2a332ce39799c1"
  ],
  "exit-status.tsv": [
    21,
    "854f944b616a6af15fb2f26f36928d589ae2c3717167465af2a417ee1d9cbac8"
  ],
  "host.txt": [
    424,
    "932c9d392675b4063daf5e62351ef75fc995dc217dd4d4003a40b5e8353e3b6f"
  ],
  "listing.log": [
    13759,
    "328cec4f2e6c7ab9f97359ecd4d4713b2027ae92696c59c004570a25e90986dd"
  ],
  "listing.time": [
    834,
    "1c2dadbc75f9c5ea9bdeab8894f3675e6c6f4ca46e0df695812f0a3e20c0475a"
  ],
  "result.tsv": [
    36,
    "cb57c48530155a1440ee4d4920f49d6da7ea1ddaa8fe58d31271c30708c14d4c"
  ],
  "source.commit": [
    41,
    "a46ce909b268eed4a19dc81205fc1759f08a30d4966e0dc1970d1a29964e3490"
  ],
  "stage0/build/cargo/release/antt": [
    60913328,
    "7a3639ac3fb5735481b003f3059294482254b891d8e72e25babe9c7e62a8f889"
  ],
  "stage0/build/compiler/backend/abi/tables/listings/src/lib.rt": [
    332271,
    "2a5acb1debb093a7256479eb12e43102df1d85501e24e9b339b794a7b73a36c5"
  ],
  "stage0/build/compiler/cli/source-hash/src/lib.rt": [
    63,
    "0e92310cc98ea6b5630f5d78793fa0ecbf5cb9357672d3daf4491f361fc95bf2"
  ],
  "stage0/build/compiler/proving/logic-hashes/src/lib.rt": [
    30372,
    "180242328fc02ecc609820d0ad91d9f233a0bc90dbd76f1bfc8dd5a33c72cf61"
  ],
  "stage0-inputs.sha256": [
    432,
    "46dae05c1cbc5080dd46ccaf87abcbca95748820ee307f606e3e4bc95df7cee7"
  ],
  "stage0.log": [
    2991,
    "9ea3b2a8061cd6725491c898b062c4db4987e81eeb5b7057aaaf768a20916fb2"
  ],
  "stage0.time": [
    976,
    "748c8e7b3a56f6da313fa4789ad54ba02f105aaea779a28e4c665663484387a3"
  ],
  "toolchain.txt": [
    762,
    "849f81bfb8a1cbe27cc60896ceb6f8b7b69cbad849cf38963007f1d20f10941a"
  ]
}
def digest(f):
    h = hashlib.sha256()
    for block in iter(lambda: f.read(262144), b""):
        h.update(block)
    return h.hexdigest()

def require(value, why):
    if not value:
        raise ValueError(why)

def verify(path):
    require(path.stat().st_size == 26331515, "archive size")
    with path.open("rb") as f:
        require(digest(f) == ZIP_SHA, "archive SHA256")
    with zipfile.ZipFile(path) as z:
        names = z.namelist()
        require(len(names) == len(MEMBERS) and set(names) == set(MEMBERS), "member names / duplicates")
        for info in z.infolist():
            size, expected = MEMBERS[info.filename]
            require(info.file_size == size, f"member size: {info.filename}")
            with z.open(info) as f:
                require(digest(f) == expected, f"member bytes: {info.filename}")
        require(z.read("source.commit").decode().strip() == PIN, "source")
        require(z.read("result.tsv") == b"compiler_satisfies_claim\tNOT_TESTED\n", "verdict")
        require(z.read("exit-status.tsv") == b"stage0\t0\nlisting\t124\n", "statuses")
        rows = z.read("stage0-inputs.sha256").decode().splitlines()
        expected_names = {s for s in MEMBERS if s.startswith("stage0/")}
        listed = set()
        for row in rows:
            sha, sep, name = row.partition("  ")
            entry = "stage0/" + name
            require(sep and entry in expected_names and entry not in listed and sha == MEMBERS[entry][1], "stage0 internal manifest")
            listed.add(entry)
        require(listed == expected_names, "stage0 completeness")
        with z.open("stage0/build/cargo/release/antt") as f:
            head = f.read(64)
        require(head[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<H", head,18)[0] == 62, "expected little-endian ELF64 x86-64 tool")
        return {"run":RUN,"source":PIN,"zip_sha256":ZIP_SHA,"members_verified":len(names),"stage0_files_verified":len(listed),
                "listing_exit":124,"listing_work_present":False,"final_verified_mir_present":False,"formal_theorem_tested":False}

if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__); p.add_argument("archive", type=Path)
    print(json.dumps(verify(p.parse_args().archive),indent=2,sort_keys=True))
