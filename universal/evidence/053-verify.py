"""Check selected native platform transcripts without counting filtered tests twice."""
from pathlib import Path
import json

path = Path(__file__).with_name("053-platform.json")
data = json.loads(path.read_text())


def require(ok, why):
    if not ok:
        raise ValueError(why)


def verify(host, lines):
    counts = [7,11,22,14] if host=="windows" else [4,11,22,11]
    if host=="windows":
        require("verified 71355 files from "+data["commit"] in lines,"snapshot")
    groups, seen = [], []
    for line in lines:
        require(not line.startswith(("error:","warning:")),line)
        if line.startswith("test result:"):
            require(len(groups)<4 and len(seen)==counts[len(groups)]==len(set(seen)),line)
            require(line.startswith(f"test result: ok. {len(seen)} passed; 0 failed; 0 ignored;"),line)
            if len(groups)>=2:
                require(" 0 filtered out;" in line,line)
            groups.append(set(seen))
            seen=[]
        elif line.startswith("test "):
            require(line.endswith(" ... ok"),line)
            seen.append(line)
    require(len(groups)==4 and not seen,"groups")
    require(groups[0]<=groups[3] and groups[1]<=groups[2],"raw coverage")
    require("test conv::tests::objects_past_32_bits_are_told_from_those_below ... ok" in groups[2],"offset")
    require("test raw::tests::unrepresentable_growth_preserves_the_room ... ok" in groups[3],"overflow")
    if host=="windows":
        require("test raw::tests_pressure::borrowed_zeroing_and_owner_reclamation ... ok" in groups[2]&groups[3],"pressure")
    for prefix in ("Checking antt-refiner ","Finished `dev` profile"):
        require(any(s.startswith(prefix) for s in lines),prefix)
    return sum(counts[2:])


for host in ("windows","linux"):
    lines=data[host]["lines"]
    print(host,verify(host,lines),"library tests")
    for part in ("test result:", "objects_past_32_bits", "Checking antt-refiner"):
        altered = [line for line in lines if part not in line]
        try:
            verify(host,altered)
        except ValueError:
            continue
        raise ValueError("missed "+part)
print("Six missing-evidence controls rejected")
