"""Verify saved reports without running binaries. Python 3.9+."""
import hashlib
import json
from pathlib import Path
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parent


def require(ok, what):
    if not ok:
        raise ValueError(what)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def check_proof(files, revision):
    require(files['input.txt'].decode().splitlines()[0] == revision, 'proof revision')
    names = ['scalar32']
    count = 4
    if 'progress.txt' in files:
        count = 13
        names += 'collapse expanded32 bounded32 narrow64 alternative32 progress preserve next_byte active_lane finish suffix gap'.split()
    required = {'input.txt', 'checkers.txt', 'check.txt', 'negative.txt', 'core.txt'}
    require(set(files) == required | {n+'.txt' for n in names[1:]}, 'proof inventory')
    check = files['check.txt'].decode()
    require(f'Lib.antt: {count} declaration(s) admitted, 0 rejected, 0 with holes' in check, 'admission')
    require(b'TypeMismatch: in \x60omitted\x60' in files['negative.txt'], 'negative control')
    for name in names:
        text = files['core.txt' if name=='scalar32' else name+'.txt'].decode()
        require([s for s in text.splitlines() if s.startswith('kernel:')]==['kernel: new','kernel: proved'], name+' kernels')
        require(text.rstrip().endswith('\npassed'), name+' verdict')
        require(f'"scalarproof.{name}" :' in text, name+' statement')
        require('axioms: none' in text, name+' assumptions')
    return f'{count} declarations, {len(names)} displayed statements'


def check_memory(files, revision):
    require(files['mp-herd/revision.txt'].decode().strip()==revision, 'memory revision')
    actual = {digest(data)+'  '+name for name,data in files.items() if name!='SHA256SUMS'}
    checks = files['SHA256SUMS'].decode().splitlines()
    require(len(actual)==len(checks)==44 and set(checks)==actual, 'member list or hash')
    summary = json.loads(files['mp-herd/results.json'])
    original = json.loads(files['034/orders.json'])
    require(len(summary)==8, 'test count')
    for arch, flag, data in [('aarch64','X3','X4'), ('riscv64','x13','x14')]:
        for bits in ('00','01','10','11'):
            key = arch+'-'+bits
            mode = 'W'+bits[0]+'R'+bits[1]
            raw = files['mp-herd/'+key+'.txt'].decode().splitlines()
            expected = ['0,0','0,1','1,1'] if bits=='11' else ['0,0','0,1','1,0','1,1']
            verdict = 'Never 0 3' if bits=='11' else 'Sometimes 1 3'
            require(raw[0]=='Test MP'+mode+' Allowed', key+' name')
            require(raw[1]=='States '+str(len(expected)), key+' count')
            require(sorted(raw[2:2+len(expected)])==[
                f'1:{flag}={s[0]}; 1:{data}={s[2]};' for s in expected], key+' states')
            require([s for s in raw if s.startswith('Observation ')]==
                    ['Observation MP'+mode+' '+verdict], key+' verdict')
            require(summary[key]==expected==sorted(original[mode]), key+' cross-check')
    return '44 member checks, 8 state sets'


def main():
    rows = json.loads((ROOT/'inventory.json').read_text())
    require(len(rows)==len({r['run'] for r in rows})>=2, 'run inventory')
    require({p.name for p in ROOT.glob('*.zip')}=={r['file'] for r in rows}, 'ZIP inventory')
    for r in rows:
        path = ROOT/r['file']
        require(path.parent==ROOT and path.name.endswith(f"-{r['run']}-1.zip"), 'filename')
        require(digest(path.read_bytes())==r['sha256'], path.name+' digest')
        with ZipFile(path) as z:
            require(z.testzip() is None and len(set(z.namelist()))==len(z.namelist()), 'ZIP integrity')
            files = {n:z.read(n) for n in z.namelist()}
        check = check_memory if path.name.startswith('memory-models-') else check_proof
        print(path.name, check(files, r['source']))


if __name__=='__main__':
    main()
