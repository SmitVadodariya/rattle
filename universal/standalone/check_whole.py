"""087. Stage 3 whole-program optimization of the same upstream fixtures."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from check_bootstrap import digest, require
from check_compilers import LIBS, compile_step, compiler, sources
from check_programs import cases
from isolated import run


def check(archives,tmp):
    src = sources(archives,tmp)
    cc = compiler(archives,tmp,3)
    out = tmp/'products'
    out.mkdir()

    def flags(deps):
        return [v for dep in deps for k in ('interface','codegen-interface')
                for v in ('--'+k,f'/out/{dep}.{k}')]

    for lib,deps in LIBS.items():
        for kind in ('interface','codegen-interface','bodies'):
            compile_step(cc,src,out,lib,kind,[*flags(deps),f'library/{lib}/src/lib.rt'])
        print('ready',lib,flush=True)
    for label,root,code,expected in cases(src):
        print(label,code,len(expected),end=' ',flush=True)
        bodies = compile_step(cc,src,out,'example','bodies',[*flags(('core','std')),root])
        args = ['-O3','--whole-program','--no-fallback','--threads','2',
                '/out/example.bodies',*[f'/out/{lib}.bodies' for lib in LIBS]]
        obj = compile_step(cc,src,out,'example','object',args)
        exe = compile_step(cc,src,out,'example','link',['--unproved','/out/example.object'])
        p = run(exe,timeout=60)
        require(p.returncode==code and p.stdout==expected and
                (b'panicked' in p.stderr if code==132 else not p.stderr),
                (label,p.returncode,p.stdout[-100:],p.stderr[:200]))
        print(digest(expected),digest(exe.read_bytes()),flush=True)
        for path in (bodies,obj,exe):
            path.unlink()
    print('41 Stage 3 whole-program O3 cases passed with fallback disabled.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    with TemporaryDirectory() as folder:
        check(parser.parse_args().archives,Path(folder))
