#!/usr/bin/env python3
"""Check preserved native receipts, without rerunning or regenerating Rattle."""
from hashlib import sha256
from pathlib import Path
import re
import sys

SOURCE_COMMIT = b"95788567530afdeef117886032b2f6d140090684"
CASES = {
    "branch": ("18060", "18061", None),
    "import_case": ("18064", "18065", None),
    "unresolved": (None, None, "nothing visible has this name"),
    "wrong_type": (None, None, "mismatched types"),
}

def validate(root, arch):
    read = lambda n: (root / n).read_bytes()
    assert b"host: " + arch.encode() + b"-unknown-linux-gnu\n" in read("host.txt")
    assert SOURCE_COMMIT + b"\n" in read("host.txt")
    assert (b"AArch64" if arch == "aarch64" else b"X86-64") in read("elf.txt")
    assert read("exit.status") == b"1\n" and read("frontend.status") == b"0\n"
    assert b"--unproved" in read("command.txt") and b"no-image" in read("command.txt")
    assert read("frontend.stderr") == (
        b"syntax: 64 batches\nnames: core\nnames: branch\nnames: import_case\nnames: unresolved\nnames: wrong_type\n"
    )
    assert re.fullmatch(rb"[0-9a-f]{64}\n", read("host-cli.sha256"))
    assert re.fullmatch(rb"[0-9a-f]{64}  Crate_core\n", read("portable/core-named.sha256"))
    assert read("portable/ranges.txt") == (
        b"branch 18059 18062\nimport_case 18062 18066\nunresolved 18066 18068\nwrong_type 18068 18070\n"
    )
    oracle = [line.split("\t", 3) for line in read("portable/expected.tsv").decode().splitlines()]
    assert {r[0]: (r[1], int(r[2])) for r in oracle} == {
        case: ("invalid", 0) if diagnostic else ("accept", 2)
        for case, (_, _, diagnostic) in CASES.items()
    }
    for case, (helper, entry, diag) in CASES.items():
        src = read(f"portable/cases/{case}.rt")
        parsed = read(f"portable/parse/{case}.antt").decode()
        raw = read(f"portable/mir/{case}.antt")
        mir = raw.decode()
        # The reference prints a singleton as x ∷ [], not [ x ].
        assert parsed.startswith("record {failures = []; pieces = ([], λ "), case
        assert "A.declared" in parsed and "A.function_item" in parsed and parsed.endswith("∷ []}\n")
        assert mir.startswith("record {failures = [];"), (case, mir[:100])
        ids = re.findall(r"\bof_code\s+(\d+)", mir)
        if diag:
            assert ids == [] and "definitions = []" in mir and "skipped = []" not in mir
            assert ('Failures.invalid "' + diag + '"') in mir
            reason = diag
        else:
            assert ids == [helper, entry] and "skipped = []" in mir
            assert "result = M.int M.u8" in mir and len(re.findall(r"M.return\s", mir)) == 2
            assert re.findall(r"M.call\s+\d+\s+\(M.function\s+(\d+)\s+\[\]\)", mir) == [helper]
            if case == "branch":
                assert len(re.findall(r"M.cond\s", mir)) == 1
                for term in ("M.constant M.bool 1", "M.constant (M.int M.u8) 7", "M.constant (M.int M.u8) 2"):
                    assert term in mir, term
            else:
                assert "M.constant (M.int M.u8) 19" in mir
                assert "A.module_item" in parsed and "A.use_item" in parsed
            reason = f"typed entry {entry} calls {helper}"
        print(case, sha256(src).hexdigest(), len(raw), sha256(raw).hexdigest(), reason)
    print(arch, "Core naming", read("portable/core-named.sha256").decode().strip())
    print(arch, "native CLI", read("host-cli.sha256").decode().strip())
    print(arch, "frontend", *[line.strip() for line in read("frontend.time").decode().splitlines()
          if "Elapsed" in line or "Maximum resident" in line], sep=" | ")

if __name__ == "__main__":
    arm, x64 = map(Path, sys.argv[1:])
    validate(arm, "aarch64")
    validate(x64, "x86_64")
    trees = [
        {str(f.relative_to(root)): f.read_bytes() for f in (root / "portable").rglob("*") if f.is_file()}
        for root in (arm, x64)
    ]
    assert trees[0] == trees[1]
    print("Native portable operand files matched byte-for-byte:", len(trees[0]))
