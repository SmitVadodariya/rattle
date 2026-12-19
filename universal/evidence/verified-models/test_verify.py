"""Exercise the verifier with modified copies in memory and in a temporary folder."""
import json
from pathlib import Path
import shutil
import tempfile
from zipfile import ZipFile
import verify


def rejected(label, fn, *args):
    try:
        fn(*args)
    except ValueError as exc:
        if label not in str(exc):
            raise
        print('Rejected', label)
    else:
        raise RuntimeError('Missed '+label)


def change(files, key, old, new):
    altered = dict(files)
    if old not in altered[key]:
        raise RuntimeError(key)
    altered[key] = altered[key].replace(old, new)
    return altered


def main():
    root = verify.ROOT
    rows = json.loads((root/'inventory.json').read_text())
    for row in rows:
        with ZipFile(root/row['file']) as z:
            files = {n:z.read(n) for n in z.namelist()}
        revision = row['source']
        if 'core.txt' in files:
            for key, old, new, label in [
                ('core.txt',b'kernel: proved',b'kernel: new','kernels'),
                ('core.txt',b'axioms: none',b'axioms: added','assumptions'),
                ('core.txt',b'passed',b'failed','verdict'),
                ('check.txt',b'0 with holes',b'1 with holes','admission'),
                ('negative.txt',b'TypeMismatch',b'Parse','negative control')
            ]:
                rejected(label,verify.check_proof,change(files,key,old,new),revision)
        else:
            key = 'mp-herd/riscv64-11.txt'
            bad = change(files,key,b'Never 0 3',b'Sometimes 1 3')
            rejected('member list',verify.check_memory,bad,revision)
            bad['SHA256SUMS'] = bad['SHA256SUMS'].replace(
                verify.digest(files[key]).encode(),verify.digest(bad[key]).encode())
            rejected('riscv64-11 verdict',verify.check_memory,bad,revision)
    with tempfile.TemporaryDirectory() as tmp:
        try:
            verify.ROOT = Path(tmp)
            for name in ['inventory.json']+[r['file'] for r in rows]:
                shutil.copyfile(root/name,verify.ROOT/name)
            with (verify.ROOT/rows[0]['file']).open('ab') as f:
                f.write(b'x')
            rejected('digest',verify.main)
        finally:
            verify.ROOT = root


if __name__ == '__main__':
    main()
