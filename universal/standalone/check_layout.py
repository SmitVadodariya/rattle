"""071. Verify the layout model is tied to its actual source, even outside the checkout."""
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[2]
SCRIPT = Path("universal/research/049-layout.py")
SOURCE = Path("rattle/library/core/src/alloc/layout.rt")


def check(root, cwd, expected=None):
    proc = subprocess.run([sys.executable, root/SCRIPT], cwd=cwd, capture_output=True,
                          text=True, timeout=30)
    if expected:
        if proc.returncode == 0 or expected not in proc.stderr or proc.stdout:
            raise RuntimeError(f"incorrect rejection for {expected}")
        return
    proc.check_returncode()
    counts = []
    for line in proc.stdout.splitlines():
        width, label, *fields = line.split()
        if label != "bits:" or fields[::2] != ["layouts", "pads", "extensions", "repetitions"]:
            raise ValueError(line)
        counts.append((int(width), *map(int, fields[1::2])))
    if counts != [(4,256,21,441,336), (6,4096,135,18225,8640), (8,65536,777,603729,198912),
                  (32,20276,9296,51225,50140), (64,20532,9854,54489,50268)]:
        raise ValueError(counts)
    return sum(sum(row[1:]) for row in counts)


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as d:
        tmp = Path(d)
        (tmp/SCRIPT).parent.mkdir(parents=True)
        shutil.copyfile(ROOT/SCRIPT, tmp/SCRIPT)
        # The current directory contains a valid source and must never mask a missing one.
        check(tmp, ROOT, "Missing Rattle layout source")
        (tmp/SOURCE).parent.mkdir(parents=True)
        (tmp/SOURCE).write_bytes(b"changed")
        check(tmp, ROOT, "Review changed Rattle layout source")
        total = check(ROOT, tmp)
        print(total, "layout comparisons from an unrelated cwd, missing and changed sources rejected")
