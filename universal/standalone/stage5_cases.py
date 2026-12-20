"""090. Native Linux Stage 5 regression slice from direct upstream program_test declarations."""
import argparse
import ast
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

from stage5 import LIBS, compile_step, digest, flags, prepare, require, run

ALLOWED = set('name srcs root output deps status proved optimize_too interpret const_eval input'.split())


def discover(src):
    for build in sorted((src/'tests').rglob('BUILD.bazel')):
        for statement in ast.parse(build.read_text()).body:
            if not isinstance(statement,ast.Expr) or not isinstance(statement.value,ast.Call):
                continue
            call = statement.value
            if not isinstance(call.func,ast.Name) or call.func.id!='program_test':
                continue
            key = str(build.parent.relative_to(src/'tests'))+':'+str(call.lineno)
            try:
                fields = {kw.arg: (132 if isinstance(kw.value,ast.Name) and kw.value.id=='PANICKED'
                                   else ast.literal_eval(kw.value)) for kw in call.keywords}
            except ValueError:
                print('SKIP',key,'computed fields')
                continue
            deps = fields.get('deps',[])
            if call.args or set(fields)-ALLOWED or deps not in ([],['//library/std'],['//library/core']):
                print('SKIP',key,'special inputs or dependencies')
                continue
            name = fields['name']
            root = build.parent/fields.get('root','src/main.rt')
            if "root" not in fields and not root.exists():
                root = root.with_suffix(".rs")
            if not root.is_file() or not all((build.parent/fields[k]).is_file() for k in ('input','output') if k in fields):
                print('SKIP',key,'nonlocal data')
                continue
            yield key,name,str(root.relative_to(src)),fields,build.parent


def execute(case,cc,src,libs,mode):
    key,name,root,f,folder = case
    code = f.get('status',0)
    std = f.get('deps')==['//library/std']
    args = [*flags(['core','std'] if std else ['core']),root]
    expected = (folder/f['output']).read_bytes() if 'output' in f else b''
    data = (folder/f['input']).read_bytes() if 'input' in f else None
    if mode=='mir' and (not f.get('interpret',True) or data is not None):
        return 'SKIP '+key+' interpreter excluded'
    with TemporaryDirectory() as d:
        out = Path(d)
        for path in libs.iterdir():
            shutil.copyfile(path,out/path.name)
        link = list(LIBS) if std else ['core']
        if mode=='native':
            compile_step(cc,src,out,'example','object',['--baseline',*args])
            exe = compile_step(cc,src,out,'example','link',['--unproved',*[f'/out/{c}.object' for c in link+['example']]])
            p = run(exe,['/tmp'],timeout=45,data=data)
            require(p.returncode==code,(p.returncode,code,p.stderr[:160]))
        else:
            compile_step(cc,src,out,'example','mir',args)
            p = run(cc,['interpret','--crate-name','example','--output','/out/result',
                       *[f'/out/{c}.mir' for c in link+['example']]],src,out,timeout=90)
            require(p.returncode==0,p.stderr[:180])
            line = (out/'result').read_text().splitlines()[0]
            require(line.startswith('aborted') if code==132 else line==f'returned {code}',(line,code))
        require(p.stdout==expected,('stdout',len(p.stdout),len(expected),p.stdout[:100]))
        return f'PASS {key} {name} {code} {len(expected)} {digest(expected)}'


def suite(cc,src,libs,mode,workers):
    cases = list(discover(src))
    def attempt(case):
        try:
            return execute(case,cc,src,libs,mode)
        except Exception as e:
            return 'FAIL '+case[0]+' '+case[1]+' '+repr(e)[:350]
    with ThreadPoolExecutor(workers) as pool:
        results = []
        for row in pool.map(attempt,cases):
            results.append(row)
            print(row,flush=True)
    counts = [sum(r.startswith(k) for r in results) for k in ('PASS','SKIP','FAIL')]
    print(mode,'selected',len(cases),'pass skip fail',*counts)
    require(counts[0] and not counts[2],'regression failure')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    parser.add_argument('--mode',choices=['native','mir'],default='native')
    parser.add_argument('--workers',type=int,default=3)
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        suite(*prepare(args.archives,Path(folder)),args.mode,args.workers)
