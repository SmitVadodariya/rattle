"""085. Exercise all five tests/main entry points on three baseline compilers."""
import argparse
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_bootstrap import archive, digest, require
from check_compilers import LIBS, U, compile_step, compiler, put, sources
from isolated import run

EXPECTED = {'unit':0, 'never':132, 'alias':7, 'success':0, 'failure':1}


def check(archives,tmp):
    src = sources(archives,tmp)
    tests = src/'tests/main'
    require({p.stem for p in tests.glob('*.rt')}==set(EXPECTED),'test inventory')
    require(digest((tests/'BUILD.bazel').read_bytes())==
            '9b1e0eda6d85177dac3b1bbb09d22fed171a1d5de94aa25f188b76e0b31679eb','expected statuses')
    out,compilers = prepare(archives,tmp)
    for case,expected in EXPECTED.items():
        std = case in ('success','failure')
        libs = list(LIBS) if std else ['core']
        flags = [v for dep in (['core','std'] if std else ['core'])
                 for kind in ('interface','codegen-interface')
                 for v in ('--'+kind,f'/out/{dep}.{kind}')]
        root = f'tests/main/{case}.rt'
        products = []
        for stage,cc in compilers.items():
            obj = compile_step(cc,src,out,case,'object',['--baseline',*flags,root])
            exe = compile_step(cc,src,out,case,'link',['--unproved',*[f'/out/{c}.object' for c in libs+[case]]])
            p = run(exe,timeout=30)
            diagnostic = b'Error: 3\n' if case=='failure' else b''
            require((p.returncode,p.stdout,p.stderr)==(expected,b'',diagnostic),
                    (case,stage,p.returncode,p.stdout,p.stderr[:200]))
            products.append((digest(obj.read_bytes()),digest(exe.read_bytes()),p.stderr))
            print(case,stage,p.returncode,*products[-1],flush=True)
            obj.unlink()
            exe.unlink()
        require(len(set(products))==1,case+' cross-stage differences')
    print('All 15 native cases matched upstream statuses, identical objects, executables and streams across stages.')


def prepare(archives,tmp):
    pins = dict(line.split('  ')[::-1] for line in (U/'evidence/083-sha256.txt').read_text().splitlines())
    out = tmp/'products'
    with archive(archives,17333158143) as outer, ZipFile(BytesIO(outer.read('slice-4.zip'))) as z:
        for crate in LIBS:
            for kind in ('interface','codegen-interface','object'):
                name = f'{crate}.{kind}'
                data = z.read(name)
                require(digest(data)==pins['baseline1/'+name],name)
                put(out/name,data)
    compilers = {stage:compiler(archives,tmp,stage) for stage in (1,2,3)}
    return out,compilers


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    with TemporaryDirectory() as folder:
        check(parser.parse_args().archives,Path(folder))
