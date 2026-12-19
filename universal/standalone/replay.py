"""Replay 063–068 from any working directory, with optional original evidence."""
import argparse
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--archives", type=Path, help="directory with <artifact-id>.zip files")
parser.add_argument("--logs", type=Path, help="directory with job-<job-id>.txt files")
args = parser.parse_args()


def run(path, *extra):
    tool = "node" if path.endswith(".cjs") else sys.executable
    print("==", path, flush=True)
    subprocess.run([tool, "universal/"+path, *extra], cwd=ROOT, check=True, timeout=120)


for stem in ("014-rv64i","016-arm64-loop","017-cross-loop"):
    run(f"research/{stem}.cjs")
run("evidence/057-contract.py")
run("standalone/platform.py")
run("standalone/controls.py")
extra = []
if args.archives:
    folder = args.archives.resolve()
    run("tools/verify-expression.py", folder/"17317350031.zip")
    run("standalone/verify.py", folder/"17317997442.zip")
    extra = [folder/"17317350031.zip"]
run("standalone/check_scalar.py", *extra)
run("standalone/check_traps.cjs")
run("standalone/check_archive.py", *([args.archives.resolve()] if args.archives else []))
run("standalone/check_receipts.py", *([args.logs.resolve()] if args.logs else []))
run("standalone/check_memory.cjs")
print("063–068 replay complete")
