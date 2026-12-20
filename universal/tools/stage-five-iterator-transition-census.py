#!/usr/bin/env python3
"""Record actual named x64 representations without assuming optimization."""
import hashlib,json,re,sys
from pathlib import Path
d=Path(sys.argv[1])
def read(n):return (d/n).read_text()
src=read("transition.mir.txt")
assert src.count("DIRECT:3101176498261701519\n")==1
assert "Const(7)" in src
function={}
for mode in ("baseline","dev"):
    listing=read(mode+".disasm.txt")
    regions=re.split(r"(?m)^([0-9a-f]+) <([^>]+)>:\n",listing)
    xs=[(regions[i+1],regions[i+2]) for i in range(1,len(regions)-2,3)
        if "transitionfixture" in regions[i+1] and "transition" in regions[i+1]
        and "transitionfixture"!=regions[i+1] and not regions[i+1].endswith("main")]
    names=[]
    for n,b in xs:
        if "transitionfixture::transition" in n or "transitionfixture$transition" in n or "transitionfixture.transition" in n:
            names.append((n,b))
    if not names:
        names=[(n,b) for n,b in xs if re.search(r"transitionfixture[^A-Za-z0-9]*transition($|[^A-Za-z0-9])",n)]
    assert len(names)==1,(mode,[n for n,_ in xs])
    symbol,body=names[0]
    (d/(mode+".transition.txt")).write_text(body)
    function[mode]={"symbol":symbol,"sha256":hashlib.sha256(body.encode()).hexdigest(),
                    "call_instructions":len(re.findall(r"\bcall\b",body)),
                    "explicit_next_name":any("IntoIter" in ln and "next" in ln for ln in body.splitlines())}
    assert body.strip()
print(json.dumps({"typed_next":3101176498261701519,"size_domain":7,"actual_native_emission":function,
                  "target_status":"not lowered: no authorized real target Window/Slot layout or move/drop specialization"},
                 sort_keys=True,indent=2))
