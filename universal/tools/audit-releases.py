"""Read historical GitHub releases without executing or extracting their contents."""
import hashlib
import json
import os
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
    return dict(tag=tag, sha256=digest, files=len(files), inner_checks=inner, **manifest)


if __name__ == '__main__':
    output = Path('evidence/history.json')
    records = []
    for run in (50459451176,50459836835,50459885545,50459969493,50459996851,
                50459999612,50460197527,50460309453,50460962795,50461265318,
                50461740653,50462035627,50462323954,50462984091,50463110872,
                50463409424,50468731614):
        tag = f'research-evidence-{run}-1'
        with tempfile.TemporaryDirectory() as tmp:
            try:
                result = inspect(tag, Path(tmp))
            except Exception as error:
                result = dict(tag=tag, error=str(error))
            records.append(result)
            print(tag, result.get('error',result.get('status')))
            output.write_text(json.dumps(records,indent=2))
