#!/usr/bin/env python3
"""Compare exact native/independent target probes and attack no production surface."""
import json
import sys
from pathlib import Path
from target_layout_context import LayoutContext, encode

p=Path(sys.argv[1])
original=(p/"original040-x64-layout.tsv").read_bytes()
def independent(name):
    return json.loads((p/name).read_text())
def reject(fn, why):
    try:fn()
    except ValueError as e:
        assert why in str(e),(why,str(e))
        return
    raise AssertionError("invalid evidence was admitted")

root=p/"cache"
x=LayoutContext(original,root)
w=LayoutContext(original,root,"wasm32-private")
assert x.namespace!=w.namespace
assert x.profile.name=="x86_64-linux"
replayed=x.replay_default_native()
assert replayed==original and x.miss_count==8 and x.hit_count==0
assert x.replay_default_native()==replayed and x.hit_count==8
(p/"default-native-replay.tsv").write_bytes(replayed)
measure={}
for c,name in ((x,"native-clang.json"),(w,"wasm32-clang.json")):
    actual=independent(name)
    wanted={q:[c.layout(q)["size"],c.layout(q)["align"]] for q in ("usize","NonNull","[u32;7]")}
    assert actual==wanted,(name,actual,wanted)
    measure[c.profile.name]={"namespace":c.namespace,"actual_abi_probe":actual}
assert w.layout("[u32;7]")["offsets"]==list(range(0,28,4))
assert w.miss_count==3 and w.hit_count==4
for q in ("usize","NonNull","[u32;7]"):
    assert x.path(q)!=w.path(q)
assert x.layout("usize")["size"]==8 and w.layout("usize")["size"]==4
assert x.layout("NonNull")["size"]==8 and w.layout("NonNull")["size"]==4
assert len(list(root.glob("*/*.json")))==11

# Same-key row copied from the other target must fail in both directions.
for source,receiver in ((x,w),(w,x)):
    q="usize"; path=receiver.path(q); saved=path.read_bytes()
    path.write_bytes(source.path(q).read_bytes())
    reject(lambda:receiver.layout(q),"cache evidence or target")
    path.write_bytes(saved)
    assert receiver.layout(q)["size"]==receiver.profile.usize_bytes
# Even a well-formed same-context altered geometry cannot override the result.
q="NonNull"; path=w.path(q); saved=path.read_bytes()
forged=json.loads(saved);forged["layout"]["size"]=8
path.write_bytes(encode(forged))
reject(lambda:w.layout(q),"cache evidence or target")
path.write_bytes(saved)

for disallowed in ("Option<u32>","IntoIter<u32,7>","Window<u32,7>","Slot<u32>","[Slot<u32>;7]"):
    reject(lambda:w.layout(disallowed),"outside the closed target scope")
reject(lambda:w.replay_default_native(),"cannot replay an x64 layout")
reject(lambda:LayoutContext(original,root,"wasm64"),"unknown layout target")
reject(lambda:LayoutContext(original.replace(b"align=8",b"align=4",1),root),"not the exact J1")
assert x.replay_default_native()==original
(p/"verified-layout-context.json").write_bytes(encode({"witnesses":measure,"byte_exact_native_replay":8,
 "cache_records":11,"cross_target_cache_rejections":2,"same_context_corrupt_rejections":1,
 "unadmitted_type_rejections":5,"unsafe_native_replay_rejected":True,"unknown_target_rejected":True,
 "forged_native_pin_rejected":True,"out_of_scope":"iterator/aggregate ABI, ownership and dynamic accesses"}))
print((p/"verified-layout-context.json").read_text(),end="")
