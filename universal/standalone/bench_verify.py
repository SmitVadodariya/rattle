"""074. Alternate full-process runs of the 059 verifier on the same saved artifact."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
from time import perf_counter_ns

BASE = "85a21f538390ba363b9543ee6117fcd4b4038843"
ORIGINAL = "9cf1f0a31fcdafdb8f49e97e584347f759981916d0c0470dd470b545d50a1107"
PASS = "059 ZIP verified by identities, 5 streams, 32 flag groups, 32 mutations rejected"
EXTRA = "059 rejected late mutation, truncation, missing row, invalid flag and wide result"


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path, help="verify.py from " + BASE)
    parser.add_argument("zip", type=Path)
    args = parser.parse_args()
    versions = {"old":args.old, "new":Path(__file__).with_name("verify.py")}
    pins = {key:sha256(path.read_bytes()).hexdigest() for key,path in versions.items()}
    if pins["old"] != ORIGINAL:
        raise ValueError("baseline")
    samples = {key:[] for key in versions}
    for i in range(6):
        for key in (("old","new") if i%2 == 0 else ("new","old")):
            start = perf_counter_ns()
            stdout = subprocess.check_output([sys.executable,"-B",versions[key],args.zip],
                                             text=True,timeout=60)
            elapsed = (perf_counter_ns()-start)/1e6
            if stdout.splitlines() != ([PASS] if key=="old" else [PASS,EXTRA]):
                raise ValueError(stdout)
            samples[key].append(round(elapsed,3))
    med = {key:round(median(values),3) for key,values in samples.items()}
    print(json.dumps(dict(original=BASE, python=sys.version.split()[0], platform=sys.platform,
        metric="wall milliseconds including startup, ZIP verification, five streams and controls",
        archive=sha256(args.zip.read_bytes()).hexdigest(), sha256=pins, samples=samples,
        medians=med, ratio=round(med["old"]/med["new"],2)),indent=2))


if __name__ == "__main__":
    main()
