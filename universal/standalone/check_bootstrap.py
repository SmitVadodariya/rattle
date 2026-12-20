"""079. Check pinned Actions ZIPs locally. No code from them is executed here."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

HERE = Path(__file__).resolve().parent
RECEIPT = json.loads((HERE.parent/'evidence/079-bootstrap.json').read_text())
COMPILERS = {
    1: 'afa2ab2610a69e38f57c0628b600283de3cd6e138a14242dfe8e93715982b764',
    2: '3afba12bb911d5190573d1c0f68495464d0339aaf7f8f4f2093ca90cd20c286c',
    3: '3766975e477db29a75ae4b765d91fe4ec3094f4bcc62986fa131cce1e2accda5',
}
IMAGE = '9980da911864f150123f594c692a61f4950289f77c9c538c1fda1681ffd30e01'


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def archive(directory, identifier):
    row, = [a for a in RECEIPT['artifacts'] if a['id']==identifier]
    path = directory/f'{identifier}.zip'
    require(path.stat().st_size == row['bytes'], path.name)
    h = sha256()
    with path.open('rb') as f:
        for block in iter(lambda: f.read(1 << 20), b''):
            h.update(block)
    require(h.hexdigest() == row['sha256'], path.name)
    z = ZipFile(path)
    require(len(set(z.namelist())) == len(z.namelist()), 'duplicate archive names')
    return z


def verify(directory):
    with archive(directory, 17331508346) as z:
        require(digest(z.read('stage1/bootstrap')) == COMPILERS[1], 'original bootstrap log')
        print('Stage 1 executable matches backend log via saved Stage 2 input')
    for stage,identifier in [(2,17335778447), (3,17352727143)]:
        with archive(directory,identifier) as z:
            binary = f'rattle-stage{stage}'
            sums = f'{COMPILERS[stage]}  {binary}\n{IMAGE}  antt-musl-image\n'
            require(z.read(f'stage{stage}-sha256.txt').decode()==sums, 'sidecar')
            require(digest(z.read(binary))==COMPILERS[stage], binary)
            require(digest(z.read('antt-musl-image'))==IMAGE, 'image')
            print('Stage',stage,'executable and image match job log and sidecar')
    with archive(directory,17352044443) as z:
        require(digest(z.read('stage2/rattle'))==COMPILERS[2], 'Stage 3 input compiler')
        require(digest(z.read('cargo/x86_64-unknown-linux-musl/release/image'))==IMAGE,'input image')
        print('Resumed Stage 3 consumed the Stage 2 compiler and image')
    bundle, = [a['sha256'] for a in RECEIPT['artifacts'] if a['id']==17352727143]
    for identifier in (17353556972,17354021316):
        with archive(directory,identifier) as z:
            require(z.read('terminal.tsv')==b'complete\t0\n','terminal phase')
            require(z.read('transport.txt').decode()==
                    f'{sums}{bundle}  accepted-stage3.zip\n','transport')
            if identifier == 17353556972:
                require(z.read('results.tsv')==
                        b'fixture\texpected_exit\tobserved_exit\tstdout_bytes\tstderr_bytes\n'
                        b'alias\t7\t7\t0\t0\nunit\t0\t0\t0\t0\n','functional exits')
                for name in ('alias','unit'):
                    require(not z.read(name+'.stdout') and not z.read(name+'.stderr'), name)
                sidecar, names = 'programs.sha256', {'alias.elf','unit.elf'}
            else:
                sidecar = 'products.sha256'
                names = {'core-products/core.'+x for x in ('interface','codegen-interface','bodies','object')}
                require(b'functional_acceptance_run\t50596048198\nstage3_archive_id\t17352727143\n'
                        in z.read('provenance.txt'),'core provenance')
            expected = [digest(z.read(name))+'  '+name for name in names]
            require(sorted(z.read(sidecar).decode().splitlines())==sorted(expected),sidecar)
            print(identifier,'verified',len(names),'products and accepted Stage 3 transport')
    print('Stage 4 scope: core only')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    verify(parser.parse_args().archives)
