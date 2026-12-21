"""Relate actual typed cleanup bodies & measured native transitions to K5.
Never silently replace generic calls with no-ops. Non-x86 cleanup remains open.
"""
from pathlib import Path
from hashlib import sha256
import csv, json, re, sys
E,K=map(Path,sys.argv[1:])
T=(E/"core-family.mir.txt").read_text()
S=(E/"core.symbols.tsv").read_text()
index={line.split("\t")[1]:line.split("\t")[2] for line in S.splitlines() if line.startswith("F\t")}
blocks={m[2]:(m[1],m[3],int(m[4])) for m in re.finditer(r'^entry=([^\t]+)\titem=(\d+)\t([\s\S]*?)^total_statements=(\d+)$',T,re.M)}
required={"window_drop":"17924270456139803606","needs_drop":"7281988228242725011","slot_drop":"3784870066559188089","array_iter_drop":"8449337010140951690","clear":"17078354789434516078","next":"3101176498261701519","take_whole":"8072197529895318436"}
for n,i in required.items():
    assert i in blocks,("missing body",n)
    assert blocks[i][0]==index[i]
graph={}
for i,(name,body,count) in blocks.items():
    direct=re.findall(r"^DIRECT:(\d+)$",body,re.M)
    methods=[line.strip() for line in body.splitlines() if ":Call(" in line and "Method(" in line]
    graph[name]={"item":i,"typed_statements":count,"direct_targets":[{"id":d,"name":index.get(d),"body_in_capture":d in blocks} for d in direct],"unresolved_method_sites":methods}
assert required["window_drop"] in re.findall(r"^DIRECT:(\d+)$",blocks[required["array_iter_drop"]][1],re.M)
assert required["needs_drop"] in re.findall(r"^DIRECT:(\d+)$",blocks[required["clear"]][1],re.M)
# Project the observed live interval through K5 checked offsets; this does not
# assert an offset was observed on a native WASM CPU or prove ownership.
proof=(K.parent/"k5/evidence/positive.antt").read_text()
def asserted(n):
    m=re.search(r"^pub wasm_"+n+r" : [^\n]+ ≡ (\d+)$",proof,re.M);assert m;return int(m[1])
stride,slots,end_field,extent=(asserted(n) for n in ["slot_size","items_offset","end_offset","iterator_size"])
assert (stride,slots,end_field,extent)==(4,8,4,36)
obs=list(map(int,(E/"native-x64.txt").read_text().splitlines()))
assert obs[0]==0 and len(obs)==1185
recs=[obs[i:i+4] for i in range(1,len(obs),4)]
live=set(); early=0;ex=0
for n,(before,some,val,after) in enumerate(recs):
    k=n%8;assert before==7-k and after==max(0,before-1)
    if some==0:
        assert before==0 and after==0 and val==0
        ex+=1
    else:
        assert some==1 and 0<=k<7 and after+1==before
        offset=slots+k*stride; assert offset%4==0 and slots<=offset<=extent-stride
        live.add(offset)
    if after:early+=1
d={"input":"256 genuine native ARM timer-derived results, 37 seven-element windows; last window overlaps by 3",
   "data_sha256":sha256((K.parent/"k4/evidence/samples.csv").read_bytes()).hexdigest(),
   "native_and_official_interpreter_observation_words":len(obs),"tested_lifetimes":len(recs),
   "ended_with_unconsumed_elements":early,"already_exhausted_before_call":ex,
   "source_u32_needs_drop":bool(obs[0]),"k5_derived_access_offsets_for_returned_values":sorted(live),
   "bytes_read_on_wasm":"not tested: these numbers are projected offsets, not a trace",
   "original_typed_cleanup_graph":graph,
   "scope":"native/interpreter output and concrete source branch only; not a proof of nontrivial destruction, per-item memory safety, target runtime, or full 040"}
(E/"cleanup-coverage.json").write_text(json.dumps(d,indent=2)+"\n")
print(json.dumps({k:v for k,v in d.items() if k!="original_typed_cleanup_graph"}))
for n in ["window_drop","needs_drop"]:print(n,graph[blocks[required[n]][0]])
