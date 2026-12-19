"""Read historical GitHub releases without executing or extracting their contents."""
import hashlib
import json
import os
import re
import io
import zipfile
from unittest.mock import patch
from pathlib import Path
import subprocess
import tarfile
import tempfile


def inspect(tag, folder):
    subprocess.run(['gh','release','download',tag,'--repo',os.environ['GITHUB_REPOSITORY'],
                    '--pattern','evidence.tar.gz*','--dir',folder],check=True,timeout=60)
    digest = hashlib.sha256((folder/'evidence.tar.gz').read_bytes()).hexdigest()
    if (folder/'evidence.tar.gz.sha256').read_text().split() != [digest,'evidence.tar.gz']:
        raise ValueError('archive digest')
    files = {}
    with tarfile.open(folder/'evidence.tar.gz','r:gz') as archive:
        for entry in archive:
            if entry.isdir():
                continue
            key = entry.name.removeprefix('./')
            if key in files or not entry.isfile():
                raise ValueError(key)
            files[key] = archive.extractfile(entry).read()
    manifest = dict(line.split('=',1) for line in files['manifest.txt'].decode().splitlines()[:4])
    if tag != f"research-evidence-{manifest['run']}-{manifest['attempt']}":
        raise ValueError('manifest identity')
    inner = 'SHA256SUMS' in files
    if inner:
        sums = files.pop('SHA256SUMS').decode().splitlines()
        actual = {hashlib.sha256(data).hexdigest()+'  '+key for key,data in files.items()}
        if {line.replace('  ./','  ',1) for line in sums} != actual:
            raise ValueError('member digest or inventory')
    recovered = []
    for name, data in files.items():
        if re.fullmatch(r"research-evidence-\d+-\d+\.zip",name):
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                if z.testzip() is not None:
                    raise ValueError(name)
                meta = dict(line.split("=",1) for line in z.read("manifest.txt").decode().splitlines()[:4])
                if name != f"research-evidence-{meta['run']}-{meta['attempt']}.zip":
                    raise ValueError(name)
                recovered.append(meta)
    if tag != "research-evidence-10-1":
        print(tag, "members",len(files),"inner",inner,"recovered",len(recovered),digest)
    return dict(recovered=recovered, tag=tag, sha256=digest, files=len(files), inner_checks=inner, **manifest)


def check_verifier(kind):
    with tempfile.TemporaryDirectory() as tmp, patch('subprocess.run'):
        folder=Path(tmp)
        arc=folder/'evidence.tar.gz'
        meta=b'commit=x\nrun=10\nattempt=1\nstatus=success\n'
        zio=io.BytesIO()
        with zipfile.ZipFile(zio,'w') as z:
            z.writestr('manifest.txt',meta.replace(b'10',b'11' if kind!='zip' else b'12'))
        data={'manifest.txt':meta, 'research-evidence-11-1.zip':zio.getvalue()}
        data['SHA256SUMS']=''.join(hashlib.sha256(b).hexdigest()+'  '+k+'\n' for k,b in data.items()).encode()
        if kind=='member': data['extra']=b'unlisted'
        with tarfile.open(arc,'w:gz') as t:
            for k,b in data.items():
                f=tarfile.TarInfo(k)
                f.size=len(b)
                t.addfile(f,io.BytesIO(b))
        (folder/'evidence.tar.gz.sha256').write_text(('bad' if kind=='outer' else hashlib.sha256(arc.read_bytes()).hexdigest())+'  evidence.tar.gz\n')
        try:
            inspect('research-evidence-10-1' if kind!='identity' else 'research-evidence-12-1',folder)
        except ValueError as e:
            if not kind:
                raise
            print('Rejected',kind,e)
        else:
            if kind:
                raise RuntimeError('Accepted corrupted fixture '+kind)


if __name__ == '__main__':
    for kind in ('','member','zip','identity','outer'):
        check_verifier(kind)
    output = Path('evidence/history.json')
    records = []
    expected = {f"research-evidence-{run}-1" for run in (50459451176,50459836835,50459885545,50459969493,50459996851,
                50459999612,50460197527,50460309453,50460962795,50461265318,
                50461740653,50462035627,50462323954,50462984091,50463110872,
                50463409424,50468731614,50475848697)}
    lines = subprocess.check_output([
        'gh','api','--paginate',f"repos/{os.environ['GITHUB_REPOSITORY']}/releases?per_page=100",
        '--jq','.[] | select(.draft == false) | .tag_name'
    ],text=True,timeout=60).splitlines()
    observed = {tag for tag in lines if re.fullmatch(r'research-evidence-\d+-\d+',tag)}
    for tag in sorted(expected | observed):
        with tempfile.TemporaryDirectory() as tmp:
            try:
                result = inspect(tag, Path(tmp))
            except Exception as error:
                result = dict(tag=tag, error=str(error))
            records.append(result)
            print(tag, result.get('error',result.get('status')))
            output.write_text(json.dumps(records,indent=2))
    if any('error' in record for record in records):
        raise SystemExit('Historical archive verification failed. Inspect history.json')
