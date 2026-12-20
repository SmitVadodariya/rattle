"""092. Execute every pinned tests/errors case and compare complete diagnostics."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_bootstrap import archive
from stage5 import compile_step, digest, prepare, put, require, run


def check(archives,tmp,cc,src,libs):
    root = tmp/'errors'
    with archive(archives,17317659395) as z, ZipFile(BytesIO(z.read('source.zip'))) as inputs:
        for path in inputs.namelist():
            if path.startswith('rattle/tests/errors/'):
                require('..' not in Path(path).parts,path)
                put(root/path.removeprefix('rattle/tests/errors/'),inputs.read(path))
    paths = sorted(p for p in root.rglob('*') if p.suffix in ('.rt','.rs'))
    require(len(paths)==286 and {p.with_suffix('.stderr') for p in paths}==
            set(root.rglob('*.stderr')),'source/diagnostic inventory')
    for kind in ('interface','codegen-interface'):
        compile_step(cc,src,libs,'low',kind,['--interface','/out/core.interface',
                     '--codegen-interface','/out/core.codegen-interface',
                     'tests/language/linked/low/src/lib.rt'])
    args = ['object','--baseline','--crate-name','app','--output','/dev/null']
    for kind in ('interface','codegen-interface'):
        for lib in ('core','std','low'):
            args.extend(['--'+kind,f'/out/{lib}.{kind}'])

    def test(path):
        p = run(cc,[*args,path.name],path.parent,libs,timeout=90)
        expected = path.with_suffix('.stderr').read_bytes()
        ok = p.returncode==1 and p.stderr==expected
        return ok,str(path.relative_to(root)),p.returncode,digest(expected),digest(p.stderr)

    with ThreadPoolExecutor(4) as pool:
        rows = list(pool.map(test,paths))
    for ok,name,code,expected,actual in rows:
        print('PASS' if ok else 'FAIL',name,code,actual,*([] if ok else [expected]))
    print('Matched',sum(r[0] for r in rows),'of',len(rows))
    require(all(r[0] for r in rows),'diagnostic mismatch')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        check(args.archives,tmp,*prepare(args.archives,tmp))
