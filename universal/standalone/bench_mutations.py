"""070. Compare two reviewed checkouts, alternating order across fresh Node processes."""
import argparse
from pathlib import Path
import hashlib
import json
import re
import statistics
import subprocess
import time

ROOT = Path(__file__).resolve().parents[2]
EXPECTED = {
    '009-wasm-differential.cjs': (64000, 1000, 1000, 657, 4),
    '010-wasm-mutation.cjs': (64000, 392000, 657, 658, 948),
}
BASE = 'a49143fd8d97bafd84364fd7ad3bc407c101c916'


def timed(path, expected):
    start = time.perf_counter_ns()
    output = subprocess.check_output(['node', path], timeout=60, text=True)
    ms = (time.perf_counter_ns() - start) / 1e6
    if tuple(map(int, re.findall(r'\d+', output))) != expected:
        raise ValueError(output)
    return round(ms, 3)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('old', type=Path, help='directory containing original 009 and 010')
    args = parser.parse_args()
    report = dict(original=BASE, node=subprocess.check_output(['node', '-v'], text=True).strip(),
                  metric='wall milliseconds, startup included', pairs=6, results={})
    for file, expected in EXPECTED.items():
        scripts = {'old': args.old/file, 'new': ROOT/'universal/research'/file}
        runs = {key: [] for key in scripts}
        for i in range(6):
            for key in (('old', 'new') if i%2 == 0 else ('new', 'old')):
                runs[key].append(timed(scripts[key], expected))
        med = {k: round(statistics.median(v), 3) for k,v in runs.items()}
        report['results'][file] = dict(expected=expected, samples=runs, medians=med,
            ratio=round(med['old']/med['new'], 2),
            sha256={k:hashlib.sha256(p.read_bytes()).hexdigest() for k,p in scripts.items()})
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
