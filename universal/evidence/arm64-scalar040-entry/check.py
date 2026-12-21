"""Verify original CI bytes and both complete independent arithmetic oracles without running binaries."""
from pathlib import Path
import hashlib,io,json,struct,sys,zipfile

def need(ok, why):
    if not ok: raise ValueError(why)
def digest(b):return hashlib.sha256(b).hexdigest()
def model(seed):
    M=2**32; edge=[0,1,2,2**31-1,2**31,M-2,M-1]
    def scalar(a,b):return ((a+b)*b)%M
    for a in edge:
        for b in edge: yield scalar(a,b)
    for _ in range(65536):
        a=(seed*1664525+1013904223)%M
        seed=(a*1664525+1013904223)%M
        yield scalar(a,seed)
r=json.loads(Path(__file__).with_name('readback.json').read_text());blob=Path(sys.argv[1]).read_bytes()
need(digest(blob)==r['zip_sha256'],'wrong artifact')
z=zipfile.ZipFile(io.BytesIO(blob))
need(z.testzip() is None and len(z.namelist())==len(r['members']) and set(z.namelist())==set(r['members']),'invalid member list')
for n,h in r['members'].items():need(digest(z.read(n))==h,n)
for name,seed in [('original',39),('mutant',40)]:
    b=z.read(name+'.elf');need(b[:6]==bytes.fromhex('7f454c460201') and struct.unpack_from('<HH',b,16)==(2,183),'not AArch64 ET_EXEC')
    off=struct.unpack_from('<Q',b,32)[0];size,count=struct.unpack_from('<HH',b,54);types={struct.unpack_from('<I',b,off+i*size)[0] for i in range(count)}
    need(1 in types and not types.intersection({2,3}),'not freestanding')
    expected=''.join(f'{x}\n' for x in model(seed)).encode();need(expected==z.read('arm64/'+name+'.stdout'),'oracle mismatch')
    print(name,len(expected),digest(expected))
