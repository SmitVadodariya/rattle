# SPDX-License-Identifier: Apache-2.0
"""Add one receipt to the already pinned, disposable Linux observation module."""
from pathlib import Path
import sys
p = Path(sys.argv[1]) / "antt/kernels/judge/src/far_retention_probe.rs"
text = p.read_text()
anchor = '        written("low-use-far.bin",&oracle);'
assert text.count(anchor) == 1
p.write_text(text.replace(anchor, anchor + '\n        written("low-use-tail.bin",&trace.tail_hints.iter().map(|row|row.1).collect::<Vec<_>>());'))
