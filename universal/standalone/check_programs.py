"""086. Native tests against checked-in array and first-program expectations."""
import argparse
from collections import Counter
from pathlib import Path
import re
from tempfile import TemporaryDirectory

from check_bootstrap import digest, require
from check_compilers import LIBS, compile_step, sources
from check_main import prepare
from isolated import run


def cases(src):
    counts = Counter()
    for suite in ('arrays','first_programs'):
        for build in sorted((src/'tests'/suite).glob('*/BUILD.bazel')):
            for block in build.read_text().split('program_test(')[1:]:
                fields = dict(re.findall(r'^    (\w+) = (.*),$',block,re.M))
                require(fields['deps']=='["//library/std"]' and 'input' not in fields,build)
                name = fields['name'].strip('"')
                status = fields.get('status','0')
                code = 132 if status=='PANICKED' else int(status)
                root = build.parent/fields.get('root','src/main.rt').strip('"')
                output = (build.parent/fields['output'].strip('"')).read_bytes() if 'output' in fields else b''
                counts[suite] += 1
                yield suite+'/'+name, str(root.relative_to(src)), code, output
    require(counts=={'arrays':15,'first_programs':26},counts)


def check(archives,tmp):
    src = sources(archives,tmp)
    out,compilers = prepare(archives,tmp)
    flags = [v for dep in ('core','std') for kind in ('interface','codegen-interface')
             for v in ('--'+kind,f'/out/{dep}.{kind}')]
    link = ['--unproved',*[f'/out/{c}.object' for c in [*LIBS,'example']]]
    for label,root,code,expected in cases(src):
        results = []
        print(label,code,len(expected),end=' ',flush=True)
        for stage in (3,2,1):
            cc = compilers[stage]
            opts = ['--baseline']
            obj = compile_step(cc,src,out,'example','object',[*opts,*flags,root])
            exe = compile_step(cc,src,out,'example','link',link)
            p = run(exe,timeout=60)
            require(p.returncode==code and p.stdout==expected and
                    (b'panicked' in p.stderr if code==132 else not p.stderr),
                    (label,stage,opts,p.returncode,p.stdout[-100:],p.stderr[:200]))
            results.append((digest(obj.read_bytes()),digest(exe.read_bytes()),p.stderr))
            obj.unlink()
            exe.unlink()
        require(len(set(results[:3]))==1,label+' baseline difference')
        print(digest(expected),results[0][1])
    print('41 cases x 3 passed. Three baseline products matched per case.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    with TemporaryDirectory() as folder:
        check(parser.parse_args().archives,Path(folder))
