"""083. Compare all 31 fresh products plus stdout across two baseline compilers."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from check_bootstrap import require, digest
from check_compilers import U, LIBS, compiler, sources, baseline, put, compare
from isolated import run


def verify_pair(first,third,tmp):
    expected = {c+'.'+k for c in LIBS for k in ('interface','codegen-interface','mir','object')}
    expected.update(('scalar.mir','scalar.object','scalar.link','stdout'))
    pins = dict(line.split('  ')[::-1] for line in (U/'evidence/083-sha256.txt').read_text().splitlines())
    require(len(expected)==32 and len(pins)==40,'inventory')
    for folder in (first,third):
        actual = {p.name for p in folder.iterdir()}
        if folder==third and 'result.txt' in actual:
            require((third/'result.txt').read_bytes()==b'returned 0\n','interpreter')
            actual.remove('result.txt')
        require(actual==expected,'product names')
    for name in sorted(expected):
        left = (first/name).read_bytes()
        require(left==(third/name).read_bytes() and digest(left)==pins['baseline1/'+name],name)
        print(name,len(left),digest(left))
    compare('fresh', (first/'stdout').read_bytes(), tmp)
    print('Stage 1 and Stage 3 matched 31 fresh products and exact stdout')


def fresh(archives,tmp):
    src = sources(archives,tmp)
    for stage in (1,3):
        folder = tmp/f'baseline{stage}'
        folder.mkdir()
        exe = baseline(compiler(archives,tmp,stage),src,folder,saved_libraries=False)
        result = run(exe,timeout=90)
        require(result.returncode==0 and not result.stderr,stage)
        put(folder/'stdout',result.stdout)
    verify_pair(tmp/'baseline1',tmp/'baseline3',tmp)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--archives',type=Path)
    mode.add_argument('--compare',type=Path,nargs=2,metavar=('FIRST','THIRD'))
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        if args.compare:
            verify_pair(*args.compare,Path(folder))
        else:
            fresh(args.archives,Path(folder))
