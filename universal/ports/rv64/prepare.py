#!/usr/bin/env python3
"""Extract only the exact, independently frozen public producer archive."""
from pathlib import Path
from zipfile import ZipFile
import hashlib,json,sys
ARCHIVE='3587f194bdfbf655b937468d254bca582ebe5e237d81906af4b65c7d7fa3bad6'
def expect(p,m):
    if not p:raise RuntimeError(m)
def main(archive,destination):
    bundle,d=Path(archive),Path(destination)
    expect(0<bundle.stat().st_size<40*1024*1024,'producer archive size')
    with bundle.open('rb') as f:
        expect(hashlib.file_digest(f,'sha256').hexdigest()==ARCHIVE,'wrong exact producer bundle')
    pin=(Path(__file__).parent/'trusted-candidate.json').read_bytes()
    registry=json.loads(pin)
    keep=tuple(registry['files'])+('candidate.json','terminal.tsv','typed-reader-x64.elf')
    d.mkdir()
    with ZipFile(bundle) as z:
        expect(z.read('candidate.json')==pin and len(z.namelist())==len(set(z.namelist())),'wrong frozen registry or duplicate archive member')
        expect(z.read('terminal.tsv')==b'complete\t0\n','producer did not successfully complete')
        for n in keep:
            expect('/' not in n and '\\' not in n,'unsafe archive name')
            f=z.getinfo(n)
            limit=134217728 if n.endswith('-native-x64.elf') else 262144
            expect(not f.is_dir() and (f.file_size==67082192 if n=='typed-reader-x64.elf' else 0<f.file_size<limit),'bad archive member '+n)
            data=z.read(f)
            if n in registry['files']:
                expect(hashlib.sha256(data).hexdigest()==registry['files'][n],'wrong hash: '+n)
            (d/n).write_bytes(data)
if __name__=='__main__':main(*sys.argv[1:])
