#!/usr/bin/env python3
"""Resolve static targets of original 040 main and classify observed boundaries."""
import json,collections,re,sys
from pathlib import Path
p=Path(sys.argv[1])
libs=("core","os","access","global","alloc","heap","std","040")
rows={}
for lib in libs:
    for line in (p/(lib+".symbols.tsv")).read_text().splitlines():
        k,n,s=line.split("\t",2)
        assert k in ("F","D") and n.isdecimal() and s
        rows.setdefault(n,set()).add((lib,k,s))
root=(p/"entry-mir.txt").read_text().splitlines()
assert root[0].startswith("entry=scalar040::main\t") and "\tresult=Int(U8)\t" in root[0]
obs=collections.Counter()
max_depth=0
direct=[]
for line in root[1:]:
    if (m:=re.fullmatch(r"DIRECT:(\d+)",line)):direct.append(m[1])
    elif (m:=re.match(r"^(\d+):([A-Za-z_]+)",line)):
        max_depth=max(max_depth,int(m[1]));obs[m[2]]+=1
    elif not re.fullmatch("total_statements=[0-9]+",line):raise ValueError("invalid typed stream")
assert obs["Loop"] and obs["Call"] and obs["WithStorage"] and obs["Call"]>=len(direct)
assert sum(obs.values())==int(root[-1].split("=")[1])
report={"actual_entry":root[0],"typed_statement_count":sum(obs.values()),"observed_nesting_depth":max_depth,
        "operations":dict(sorted(obs.items())),
        "direct_call_sites":len(direct),"non_direct_call_sites":obs["Call"]-len(direct),
        "static_targets":[{"id":n,"sites":k,"resolved_in_materialized_mir":[list(x) for x in sorted(rows.get(n,set()))]}
                          for n,k in sorted(collections.Counter(direct).items(),key=lambda it:(-it[1],it[0]))],
        "target_eligibility":"rejected: outside current scalar/branch/leaf-call emitter contract"}
print(json.dumps(report,indent=2,sort_keys=True))
