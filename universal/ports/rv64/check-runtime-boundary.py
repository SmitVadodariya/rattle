#!/usr/bin/env python3
"""Check the original runtime-regression boundary without emitting an ELF."""
from hashlib import sha256
from pathlib import Path
from wire_v4_rv64 import Refused,packet_graph,Function,j,need
import json
ROOT=Path(__file__).resolve().parent/'evidence'
o=ROOT/'v4-original'
n=ROOT/'v4-total'
main=(o/'original-main.jsonl').read_bytes()
partial=(o/'original-add_lanes.part').read_bytes()
runtime=(n/'resolve-index.txt').read_text()
leaf=(n/'original-add_lanes.jsonl').read_bytes()
diagnostic=(o/'original-add_lanes.stderr').read_text().strip()
full_root=[j(x) for x in main.decode('ascii').splitlines()]
edges=[x['callee'] for x in full_root if x.get('op')=='direct_call']
need(edges==['18098866507862808553','2483081117579014608','7110896757933255108'],'runtime edge inventory changed')
need('StaticPointer(ItemId { hash: 17347336592707379144 })' in diagnostic and
     all(x in runtime for x in ('width_mixed::file-path-0','std::rt::enter_main','std::rt::leave_main')),'missing original typed evidence')
refused=[]
try:
    Function(partial)
except Refused as e:
    refused.append({'case':'exact original leaf','reason':str(e)})
else:raise RuntimeError('incomplete original leaf admitted')
try:
    # Explicit rejection-only control: even a same-named pure leaf cannot
    # turn the runtime root into a closed program. Never generate code from it.
    packet_graph({'width_mixed::main':main,'width_mixed::add_lanes':leaf},'width_mixed::main')
except Refused as e:
    need('unbound or recursive ItemId' in str(e),'unexpected runtime refusal')
    refused.append({'case':'original runtime root (negative-only)','reason':str(e)})
else:raise RuntimeError('runtime root admitted without its dependencies')
print(json.dumps({'original_runtime_portable':False,'return_name':'closed-scalar gate refused command',
                  'original_root_sha256':sha256(main).hexdigest(),'static_file_id':'17347336592707379144',
                  'typed_edges':edges,'refusals':refused},indent=2))
