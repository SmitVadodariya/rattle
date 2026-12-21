#!/usr/bin/env python3
"""Validate a byte-evidence envelope. No execution, network or mutation."""
import hashlib, json, sys
from pathlib import Path
def need(condition,msg):
    if not condition:
        raise ValueError(msg)
def verify(file):
    root=file.resolve().parent
    data=json.loads(file.read_text('utf8'))
    for k in ('run','attempt','job','case','source','revision','toolchain','host','target','mode','utc','privacy','outcome','oracle_source'):
        need(isinstance(data.get(k),(str,int)) and bool(str(data[k]).strip()),'missing '+k)
    need(isinstance(data.get('argv'),list) and data['argv'] and all(isinstance(x,str) for x in data['argv']),'missing argument array')
    need(data['mode'] in ('native-hosted','native-board','emulated','interpreted','build-only','not-run'),'mode')
    need(data['privacy'] in ('public-reviewed','owner-private','restricted'),'privacy')
    need(data['outcome'] in ('pass','fail','observed','expected-rejection','skipped','cancelled','timeout','not-run','historical-partial'),'outcome')
    need('exit' in data and (type(data['exit']) is int or data['exit'] is None),'exit must be integer or null')
    need(data['exit'] is not None or isinstance(data.get('exit_note'),str) and data['exit_note'].strip(),'missing exit reason')
    fields=('input','stdin','expected','stdout','stderr')
    roles=data.get('files',{})
    need(all(k in roles for k in fields),'missing role')
    digests={}
    for role,info in roles.items():
        need(isinstance(info,dict),role+': invalid descriptor')
        if 'unavailable' in info:
            need(len(info)==1 and isinstance(info['unavailable'],str) and info['unavailable'].strip(),role+': ambiguous absence')
            continue
        p=Path(info['path'])
        need(not p.is_absolute() and '..' not in p.parts,role+': unsafe path')
        actual=(root/p).resolve(strict=True)
        need(root in actual.parents and actual.is_file(),role+': escaped root or not file')
        h=hashlib.sha256(); n=0
        with actual.open('rb') as fd:
            while True:
                block=fd.read(1024*1024)
                if not block:break
                h.update(block);n+=len(block)
        need(type(info.get('bytes')) is int and info['bytes']==n and info.get('sha256')==h.hexdigest(),role+': byte count/digest mismatch')
        digests[role]=h.hexdigest()
    if data['outcome']=='pass':
        need(all(k in digests for k in fields) and data['exit']==0,'pass cannot have missing roles or nonzero exit')
        need(digests['stdout']==digests['expected'],'pass expected/actual stdout differ')
    return {'outcome':data['outcome'],'checked':len(digests),'missing':sorted(set(roles)-digests.keys())}
if __name__=='__main__':
    try:
        result=verify(Path(sys.argv[1]))
        print(json.dumps(result,sort_keys=True))
    except (ValueError,KeyError,IndexError,OSError,TypeError) as e:
        print(str(e),file=sys.stderr);sys.exit(1)

