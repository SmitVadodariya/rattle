#!/usr/bin/env python3
"""Prepare 040's exact source plus a no-stdout, core-only reference probe."""
import hashlib
import itertools
import json
import re
import sys
from pathlib import Path

SOURCE_BLOB="7f19baf6d8986971c676b373fc33724af2e08752"
COMPARATOR_BLOB="3968277ae53488871cc48d642071019df7316abe"
MASK=2**32-1

def blob(data):
    return hashlib.sha1(b"blob "+str(len(data)).encode("ascii")+b"\0"+data).hexdigest()

def require(test, reason):
    if not test:
        raise ValueError(reason)

def oracle_rows():
    edges=[0,1,2,2**31-1,2**31,MASK-1,MASK]
    state=39
    for a,b in itertools.product(edges,repeat=2):
        yield (a*b+b*b)&MASK
    for _ in range(65536):
        a=(1664525*state+1013904223)%(2**32)
        state=(1664525*a+1013904223)%(2**32)
        yield (a*state+state*state)&MASK

def prepare(snapshot, out):
    src=snapshot/"universal/fixtures/scalar/src/main.rt"
    cmp=snapshot/"universal/research/040-compare-scalar.cjs"
    original, comparator=src.read_bytes(),cmp.read_bytes()
    require(blob(original)==SOURCE_BLOB, "wrong 040 source blob: "+blob(original))
    require(blob(comparator)==COMPARATOR_BLOB, "wrong 040 comparator blob: "+blob(comparator))
    main=original.decode("utf-8")
    match=re.search(r"(?m)^fn scalar\(a: u32, b: u32\) -> u32 \{\n[^\n]+\n\}",main)
    require(match is not None,"pinned scalar location changed")
    rows=list(oracle_rows())
    require(len(rows)==65585,"wrong corpus size")
    count,simple,weighted=len(rows),sum(rows),sum(i*x for i,x in enumerate(rows,1))
    require(0<=simple<2**64 and 0<=weighted<2**64,"fingerprint values exceed u64")
    expected=("\n".join(map(str,rows))+"\n").encode("ascii")
    exact=out/"exact"/"src"
    ref=out/"reference"/"src"
    exact.mkdir(parents=True)
    ref.mkdir(parents=True)
    (exact/"main.rt").write_bytes(original)
    (exact.parent/"BUILD.bazel").write_text('load("//bazel:rules.bzl", "rattle_binary")\n\nrattle_binary(\n    name = "scalar",\n    deps = ["//library/std"],\n)\n',encoding="utf-8")
    (out/"expected.txt").write_bytes(expected)
    # No stdout, syscalls, allocations, foreign code, or standard library.
    # The candidate function is copied unchanged. The compiled program checks
    # each value against a widened distributive expression and the whole corpus
    # against two constants generated independently above. Success is exit 0.
    probe="""#![dialect(Rust)]

{scalar}

fn alternative(a: u32, b: u32) -> u32 {{
    let aa = a as u64;
    let bb = b as u64;
    (aa.wrapping_mul(bb).wrapping_add(bb.wrapping_mul(bb))) as u32
}}

fn main() -> u8 {{
    let edges = [0u32, 1, 2, 0x7fffffff, 0x80000000, 0xfffffffe, 0xffffffff];
    let mut i = 0usize;
    let mut count = 0u64;
    let mut plain = 0u64;
    let mut weighted = 0u64;
    while i < 7 {{
        let mut j = 0usize;
        while j < 7 {{
            let a = edges[i];
            let b = edges[j];
            let x = scalar(a, b);
            if x != alternative(a, b) {{ return 2; }}
            count = count + 1;
            plain = plain + (x as u64);
            weighted = weighted + count * (x as u64);
            j = j + 1;
        }}
        i = i + 1;
    }}
    let mut seed = 39u32;
    let mut runs = 0usize;
    while runs < 65536 {{
        seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
        let a = seed;
        seed = seed.wrapping_mul(1664525).wrapping_add(1013904223);
        let x = scalar(a, seed);
        if x != alternative(a, seed) {{ return 3; }}
        count = count + 1;
        plain = plain + (x as u64);
        weighted = weighted + count * (x as u64);
        runs = runs + 1;
    }}
    // A known omitted-term negative case is different from the full expression.
    if scalar(3, 5) == 15 {{ return 4; }}
    if count != {count}u64 || plain != {sum}u64 || weighted != {weighted}u64 {{ return 5; }}
    0
}}
""".format(scalar=match[0],count=count,sum=simple,weighted=weighted)
    (ref/"main.rt").write_text(probe,encoding="utf-8")
    require((exact/"main.rt").read_bytes()==original and match[0] in (ref/"main.rt").read_text(),"fixture not conserved")
    record={"fixture_blob":SOURCE_BLOB,"comparator_blob":COMPARATOR_BLOB,
            "original_source_sha256":hashlib.sha256(original).hexdigest(),
            "reference_source_sha256":hashlib.sha256(probe.encode()).hexdigest(),
            "rows":count,"sum":simple,"weighted_sum":weighted,
            "expected_stdout_sha256":hashlib.sha256(expected).hexdigest()}
    (out/"manifest.json").write_text(json.dumps(record,sort_keys=True,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(record,sort_keys=True))

if __name__=="__main__":
    prepare(*(Path(x) for x in sys.argv[1:]))
