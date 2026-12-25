"""Validate the original native/host CI ZIPs without executing any archived ELF."""
from collections import Counter
from hashlib import sha256
from pathlib import Path,PurePosixPath
import json,re,struct,sys,zipfile

def digest(b):return sha256(b).hexdigest()
def load(path,expected):
    data=Path(path).read_bytes()
    if digest(data)!=expected:raise ValueError('container digest')
    with zipfile.ZipFile(path) as z:
        ns=z.namelist()
        if len(ns)!=len(set(ns)) or z.testzip() or any(p.startswith('/') or '..' in PurePosixPath(p).parts or '\\' in p or z.getinfo(p).file_size>8*2**20 for p in ns):
            raise ValueError('unacceptable ZIP')
        return {p:z.read(p) for p in ns}
def audit(c,n,ch,nh):
    x=load(c,ch);y=load(n,nh)
    manifest=x['manifest']
    if manifest!=y['manifest'] or x['provenance']!=y['provenance']:raise ValueError('transport divergence')
    items={r[68:]:r[:64] for r in manifest.decode().splitlines() if re.fullmatch('[0-9a-f]{64}  \\./.+',r)}
    if set(items)!=set(x)-{'manifest'} or any(digest(x[k])!=v for k,v in items.items()):raise ValueError('manifest identity')
    if 'thead' not in y['board.txt'].decode().lower() or 'Linux riscv64' not in y['board.txt'].decode():raise ValueError('physical host')
    if b'candidate=7806df30c5b1125d52f4c8c855d84972de7dbacc' not in x['provenance']:raise ValueError('candidate')
    h=json.loads(x['results-host.json']);b=json.loads(y['results-rv64.json'])
    if h['cases']!=b['cases'] or h['rejected']!=b['rejected'] or b['machine']!=243 or h['machine']!=62:raise ValueError('host cross parity')
    if digest(x['dynamic-rv64.elf'])!=b['sha256'] or digest(x['dynamic-host.elf'])!=h['sha256']:raise ValueError('ELF seal')
    expected_report=x['checks/x64/overflow.stderr'].replace(b'width-overflow.rt',b'rv64-abi-orig.rt')
    if b'panicked at build/capsule/rv64-abi-orig.rt:10:5:' not in expected_report:raise ValueError('panic site')
    if len(b['cases'])!=198 or len(set(r['case'] for r in b['cases']))!=198:raise ValueError('case count')
    sides=Counter()
    for row in b['cases']:
        a=[int(v,16) for v in row['argv']]
        wide=sum(a[j] for j in (0,2,4,6,8))
        if [a[j] for j in (1,3,5,7)]!=[129,0x80000001,255,0xffffffff]:wide=0
        rc=0 if wide<2**64 else -4
        out=f'{wide:016x}\n'.encode() if rc==0 else b''
        err=b'' if rc==0 else expected_report
        if not row['pass_check'] or (row['returncode'],bytes.fromhex(row['stdout']),bytes.fromhex(row['stderr']))!=(rc,out,err):raise ValueError(('wrong case',row['case']))
        sides[rc]+=1
    if dict(sides)!={0:139,-4:59} or len(b['rejected'])!=8 or any(row['returncode']!=126 or row['stdout'] or row['stderr'] for row in b['rejected']):raise ValueError('outcome counts')
    for i,k in enumerate(('original','mutant')):
        n=int(bytes.fromhex(b['cases'][i]['stdout']),16);rc=73 if n==0x8a00000000000199 else 91
        if x[k+'-native.status']!=f'{rc}\n'.encode() or x[k+'-interpreter.status']!=f'returned {rc}\n'.encode():raise ValueError('independent fixture')
    return dict(cross_members=len(x),native_members=len(y),verified_manifest_files=len(items),cases=len(b['cases']),distinct_arguments=len({tuple(r['argv']) for r in b['cases']}),success=sides[0],sigill=sides[-4],invalid_inputs=8,typed_mutations=7,rv64_elf_sha256=b['sha256'],normal_fixture_x64_and_interpreter=[73,91],candidate=x['provenance'].decode().splitlines()[0],host=y['board.txt'].decode().splitlines(),dynamic_lowered_source=digest(x['leaf.c']))
if __name__=='__main__':print(json.dumps(audit(*sys.argv[1:]),indent=2))
