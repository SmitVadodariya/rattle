"""093. Exercise the optimize_too subset of the direct Stage 5 program tests."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from stage5 import LIBS, compile_step, digest, flags, require, run, sources, verify
from stage5_cases import discover


def check(archives,tmp):
    cc = verify(archives,tmp)
    src = sources(archives,tmp)
    out = tmp/'opt'
    out.mkdir()
    for lib,deps in LIBS.items():
        for kind in ('interface','codegen-interface','bodies'):
            compile_step(cc,src,out,lib,kind,[*flags(deps),f'library/{lib}/src/lib.rt'])
    cases = [case for case in discover(src) if case[3].get('optimize_too')]
    require(len(cases)==50,'selection')
    for key,name,root,f,folder in cases:
        std = f.get('deps')==['//library/std']
        libs = list(LIBS) if std else ['core']
        deps = ['core','std'] if std else ['core']
        bodies = compile_step(cc,src,out,'example','bodies',[*flags(deps),root])
        opts = ['-O3','--whole-program','--no-fallback','--threads','2']
        obj = compile_step(cc,src,out,'example','object',
                           [*opts,*[f'/out/{lib}.bodies' for lib in ['example',*libs]]])
        exe = compile_step(cc,src,out,'example','link',['--unproved','/out/example.object'])
        expected = (folder/f['output']).read_bytes() if 'output' in f else b''
        data = (folder/f['input']).read_bytes() if 'input' in f else None
        p = run(exe,['/tmp'],timeout=45,data=data)
        code = f.get('status',0)
        require((p.returncode,p.stdout)==(code,expected),(key,p.returncode,p.stderr[:160]))
        print('PASS',key,name,code,len(expected),digest(expected),flush=True)
        for product in (bodies,obj,exe):
            product.unlink()
    print('50 optimized programs passed')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    with TemporaryDirectory() as folder:
        check(parser.parse_args().archives,Path(folder))
