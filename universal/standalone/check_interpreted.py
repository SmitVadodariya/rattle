"""088. Check upstream expectations through the Stage 3 MIR interpreter."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory

from check_bootstrap import digest, require
from check_compilers import LIBS, U, compile_step, compiler, sources
from check_programs import cases
from isolated import run


def check(archives,tmp):
    src = sources(archives,tmp)
    cc = compiler(archives,tmp,3)
    out = tmp/'products'
    out.mkdir()
    pins = dict(line.split('  ')[::-1] for line in (U/'evidence/083-sha256.txt').read_text().splitlines())

    def flags(deps):
        return [v for dep in deps for k in ('interface','codegen-interface')
                for v in ('--'+k,f'/out/{dep}.{k}')]

    for lib,deps in LIBS.items():
        for kind in ('interface','codegen-interface','mir'):
            p = compile_step(cc,src,out,lib,kind,[*flags(deps),f'library/{lib}/src/lib.rt'])
            require(digest(p.read_bytes())==pins['baseline1/'+p.name],p.name)
    excluded = set()
    for label,root,code,expected in cases(src):
        build = (src/root).parent/'BUILD.bazel'
        if not build.exists():
            build = build.parent.parent/'BUILD.bazel'
        if 'interpret = False,' in build.read_text():
            excluded.add(label)
            print('Excluded upstream',label)
            continue
        print(label,code,len(expected),end=' ',flush=True)
        mir = compile_step(cc,src,out,'example','mir',[*flags(('core','std')),root])
        args = ['interpret','--crate-name','example','--output','/out/outcome',
                *[f'/out/{lib}.mir' for lib in [*LIBS,'example']]]
        p = run(cc,args,src,out,timeout=120)
        require(p.returncode==0,(label,p.stderr[:300]))
        outcome = out/'outcome'
        line = outcome.read_text().splitlines()[0]
        require(line.startswith('aborted') if code==132 else line==f'returned {code}',(label,line))
        require(p.stdout==expected,(label,p.stdout[-120:]))
        print(digest(expected),digest(mir.read_bytes()),flush=True)
        mir.unlink()
        outcome.unlink()
    require(excluded=={'arrays/large','arrays/patterns','arrays/rows'},excluded)
    print('38 Stage 3 interpreted outcomes and stdout streams passed.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    with TemporaryDirectory() as folder:
        check(parser.parse_args().archives,Path(folder))
