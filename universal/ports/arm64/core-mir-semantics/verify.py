#!/usr/bin/env python3
"""Check independent outputs and the operation counts from native AnTT."""
import json
from pathlib import Path
import sys

root = Path(sys.argv[1])
values = json.loads((root / "observations.stdout").read_text()).split(";")
rows = [line.split("\t") for line in (root / "expected.tsv").read_text().splitlines()]
mode = sys.argv[2] if len(sys.argv) > 2 else "all"
assert mode in {"all", "branch-only"}
if mode == "branch-only":
    rows = [row for row in rows if row[0] in {"branch-entry", "choose-false", "choose-true"}]
assert len(values) == len(rows) == (3 if mode == "branch-only" else 7), values
table = ["case\tfunction\targs\tactual\tcall\talloc\tfree\tloads\tstores\tlive"]
for raw, (name, function, args, expected, calls) in zip(values, rows, strict=True):
    head = f"{name}\t{function}\t{args}\t"
    if not expected.isdecimal():
        assert raw == expected, (name, raw, expected)
        table.append(head + raw + "\t-\t-\t-\t-\t-\t-")
    else:
        value, actual_calls, alloc, freed, loads, stores, live = map(int, raw.split(":"))
        assert value == int(expected) and actual_calls == int(calls), (name, raw, expected, calls)
        assert 0 < alloc == freed and loads > 0 and stores > 0 and live == 0, (name, raw)
        table.append(head + "\t".join(raw.split(":")))
text = "\n".join(table) + "\n"
(root / "observations.tsv").write_text(text)
print(text, end="")
