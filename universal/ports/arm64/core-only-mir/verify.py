#!/usr/bin/env python3
"""Assert genuine emitted code and reject controls, before comparing hosts."""
from hashlib import sha256
from pathlib import Path
import re
import sys

root = Path(sys.argv[1])
oracle = {}
for line in (root / "expected.tsv").read_text().splitlines():
    case, status, count, reason = line.split("\t")
    assert case not in oracle and reason
    oracle[case] = (status, int(count))
expected = {"branch": 2, "import_case": 2, "unresolved": 0, "wrong_type": 0}
assert {k: v[1] for k, v in oracle.items()} == expected
assert all(oracle[k][0] == ("accept" if v else "invalid") for k, v in expected.items())
assert (root / "core-named.sha256").stat().st_size > 64
for case, want in expected.items():
    parsed = (root / "parse" / f"{case}.antt").read_text()
    assert parsed.startswith("record {failures = [];"), (case, parsed[:150])
    assert re.search(r"pieces\s*=\s*\[\s*\(", parsed), case
    raw = (root / "mir" / f"{case}.antt").read_bytes()
    mir = raw.decode("utf-8")
    assert mir.startswith("record {failures = [];"), (case, mir[:200])
    got = len(re.findall(r"\bof_code\b", mir))
    assert got == want, (case, got, want, mir[:600])
    if want:
        assert "skipped = []" in mir, (case, mir[:600])
        assert re.search(r"\bcall\s", mir) and re.search(r"\breturn\s", mir), (case, mir[:600])
    else:
        assert "skipped = []" not in mir and "definitions = []" in mir, (case, mir[:600])
        assert not re.search(r"\b(?:no_fuel|internal_error)\b", mir), (case, mir[:600])
        assert re.search(r"\binvalid\b", mir), (case, mir[:600])
    print(case, "definitions", got, "bytes", len(raw), "sha256", sha256(raw).hexdigest())
