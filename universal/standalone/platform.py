"""Check the selected 058 CI receipts and summarize process counters in MiB."""
from copy import deepcopy
from pathlib import Path
import json
import re

REVISION = "f21f5373afc1c6857ab337abf91f4be32cc5dc18"
# The first two groups deliberately select raw tests. All later suites are complete.
SUITES = {
    "linux": [(4, 7), (11, 11), (22, 0), (11, 0), (29, 0), (1, 0), (26, 0)],
    "windows": [(7, 7), (11, 11), (22, 0), (14, 0), (1, 0), (28, 0), (1, 0), (26, 0)],
}
RESULT = re.compile(r"test result: ok\. (\d+) passed; 0 failed; 0 ignored; "
                    r"0 measured; (\d+) filtered out; finished in [0-9]+(?:\.[0-9]+)?s")


def require(ok, label):
    if not ok:
        raise ValueError(label)


def verify(record):
    require(record["revision"] == REVISION and record["run"] == 50508606314, "058 identity")
    require(record["jobs"] == {"linux": 155847625781, "windows": 155847821936}, "058 jobs")
    for host, counts in SUITES.items():
        rows = record[host]
        totals = []
        suites = []
        for line in rows:
            if line.startswith("test result:"):
                match = RESULT.fullmatch(line)
                require(match, host+" test verdict")
                totals.append(tuple(map(int, match.groups())))
            if line.startswith("Running tests"):
                test = re.match(r"Running tests[\\/](\w+)\.rs ", line)
                require(test, host+" test name")
                suites.append(test[1])
        require(totals == counts, host+" counts")
        expected = ["door", "sessions", "machine"]
        if host == "windows":
            expected.insert(0, "session_probe")
        require(suites == expected, host+" integration suites")
        require(any(x.startswith("Checking antt-refiner ") for x in rows), host+" refiner")
        require(any(x.startswith("Finished `dev` profile") for x in rows), host+" dev build")
        require(not any("FAILED" in x or x.startswith("error:") for x in rows), host+" failure")

    lines = record["windows"]
    require([s for s in lines if s.startswith("verified ")] ==
            ["verified 71377 files from "+REVISION], "export")
    series = [s.split("MEM ",1)[1].split() for s in lines if "MEM " in s]
    require(len(series) == 25 and series[0][:2] == ["0", "start"], "start")
    require(lines.count("Session sweep complete") == 1 and
            not any("MEM " in s for s in lines[lines.index("Session sweep complete"):]), "final marker")
    peak_commit = peak_working = 0
    for row in series:
        require(len(row) == 6 and all(s.isdecimal() for s in row[2:]), "memory record")
        commit, rss, peak, peak_rss = map(int, row[2:])
        require(0 < commit <= peak and 0 < rss <= peak_rss, "counters")
        require(peak >= peak_commit and peak_rss >= peak_working, "decreasing peak")
        peak_commit, peak_working = peak, peak_rss
    base = int(series[0][2])
    samples = []
    for kind, counts in [("judge", [1,2,4,8,4,2,1]), ("values", [1,2,4,2,1])]:
        for n in counts:
            i = 2*len(samples)+1
            live, drop = series[i:i+2]
            require(live[:2] == [str(n),kind] and drop[:2] == [str(n),"drop"], "order")
            require(int(drop[2]) < int(live[2]) and int(drop[2]) <= base+16*2**20, "retention")
            samples.append((kind,n,int(live[2]),int(live[3]),int(drop[2])))
    return samples


def controls(data):
    changes = [
        ("windows","MEM 8 judge",None), ("windows","MEM 4 values",None),
        ("windows","MEM 1 drop",None), ("windows","Session sweep complete",None),
        ("windows","test result:",None), ("windows","verified 71377",None),
        ("windows","verified 71377","verified 71376"),
        ("windows","start 860160 4784128 872448","start 860160 4784128 1"),
        ("windows","172818432 13025280 172818432","172818432 13025280 999999999"),
        ("linux","0 filtered out","9 filtered out"), ("linux","door.rs","machine.rs"),
        ("windows","Session sweep complete","Session sweep complete\ntest result: failed."),
    ]
    for host, needle, replacement in changes:
        bad = deepcopy(data)
        rows = bad[host]
        index = next(i for i,s in enumerate(rows) if needle in s)
        line = rows.pop(index)
        if replacement is not None:
            rows[index:index] = line.replace(needle, replacement).splitlines()
        try:
            verify(bad)
        except ValueError:
            continue
        raise ValueError("undetected "+needle)
    return len(changes)


if __name__ == "__main__":
    data = json.loads(Path(__file__).with_name("platform.json").read_text())
    samples = verify(data)
    count = controls(data)
    print("kind sessions private_MiB working_MiB post_drop_private_MiB")
    for kind,n,*vals in samples:
        print(kind,n,*[round(x/2**20,2) for x in vals])
    print(len(samples),"cycles verified and",count,"evidence controls rejected")
