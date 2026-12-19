"""Check the original 046 ABI ZIP and its native ARM companion without executing either."""
import hashlib
import json
from pathlib import Path
import sys
import zipfile


def require(ok, label):
    if not ok:
        raise ValueError(label)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def read(path, digest):
    require(sha(path.read_bytes()) == digest, path.name)
    with zipfile.ZipFile(path) as z:
        require(len(set(z.namelist())) == len(z.namelist()), 'duplicate ZIP entry')
        return {k: z.read(k) for k in z.namelist()}


def verify(abi_path, native_path):
    abi = read(abi_path, '30f7037d1b22d2025fb6bbee3e0220be044d41e2ea217ebfcbbcc4ade3419e8e')
    native = read(native_path, 'fc90b8bf4c4d607c16d7fee593de3a5852843c2b692e947e724992f1e59013ab')
    require(abi['manifest.txt'].decode().splitlines()[:4] == [
        'commit=56d39361c5204911c5c7674d3be4952b581d2550','run=50477306319',
        'attempt=1','status=success'], 'wrong run')
    sums = abi.pop('SHA256SUMS').decode().splitlines()
    require(len(sums)==len(abi)==137 and set(sums)=={
        sha(data)+'  ./'+key for key,data in abi.items()}, 'member inventory')
    require(native['input-checks.txt'].decode().splitlines()==[
        line[66:]+': OK' for line in sums], 'native input checks')
    require(sha(abi['043/rust.stdout'])=='9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da','Rust stdout')
    for name in ['033','036']:
        require(native[name+'.bin']==abi[name+'/expected.bin'], name)
    states = json.loads(abi['034/orders.json'])
    for trial in range(1,6):
        rows = native[f'035-{trial}.txt'].decode().splitlines()
        require(len(rows)==4,'missing rows')
        for key,row in zip(('W0R0','W0R1','W1R0','W1R1'),rows):
            name,*fields = row.split()
            counts = list(map(int,fields))
            require(key==name and len(counts)==4 and min(counts)>=0 and sum(counts)==131072,key)
            require(all(not n or f'{i//2},{i%2}' in states[key] for i,n in enumerate(counts)),key)
            require(key!='W1R1' or counts[2]==0,'stale after synchronization')
    print('046 verified 137 ABI members, Rust output, two ARM binaries and five ARM trials')


if __name__=='__main__':
    verify(*map(Path,sys.argv[1:]))
