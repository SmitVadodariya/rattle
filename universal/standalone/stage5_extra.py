"""094. Additional Stage 5 native cases with local dependencies or arguments."""
import argparse
import ast
import shutil
import subprocess
from pathlib import Path
from struct import pack
from tempfile import TemporaryDirectory

from stage5 import LIBS, U, compile_step, digest, flags, prepare, require, run


def declarations(folder,rule):
    tree = ast.parse((folder/'BUILD.bazel').read_text())
    for node in tree.body:
        if not isinstance(node,ast.Expr) or not isinstance(node.value,ast.Call):
            continue
        call = node.value
        if isinstance(call.func,ast.Name) and call.func.id==rule:
            fields = {}
            for kw in call.keywords:
                v = kw.value
                if isinstance(v,ast.Name) and v.id=='DEPS':
                    v, = [a.value for a in tree.body if isinstance(a,ast.Assign)
                          and isinstance(a.targets[0],ast.Name) and a.targets[0].id=='DEPS']
                fields[kw.arg] = 132 if isinstance(v,ast.Name) and v.id=='PANICKED' else ast.literal_eval(v)
            yield call.lineno,fields


def source(folder,f,default):
    p = folder/f.get('root','src/'+default+'.rt')
    return p if p.exists() else p.with_suffix('.rs')


def execute(key,cc,src,libs,out):
    package,line = key.split(':')
    folder = src/'tests'/package
    f, = [v for n,v in declarations(folder,'program_test') if n==int(line)]
    if any(k in f for k in ('loopback','processor')):
        return 'SKIP '+key+' '+f['name']
    return application(package,key,f,folder,cc,src,libs,out)


def application(package,key,f,folder,cc,src,libs,out):
    deps,linked = dependencies(f,folder,cc,src,libs,out)
    opts = [v for k,value in f.get('crate_env',{}).items() for v in ('--env','example/'+k+'='+value)]
    root = str(source(folder,f,'main').relative_to(src))
    compile_step(cc,src,out,'example','object',['--baseline',*opts,*flags(deps),root])
    exe = compile_step(cc,src,out,'example','link',['--unproved',*[f'/out/{c}.object' for c in [*linked,'example']]])
    if package=='programs/quadratic/solve':
        # Literal doubles in the upstream genrule. No shell evaluation.
        data,expected = pack('<ddd',1,-5,6),pack('<d',3)
    else:
        data = (folder/f['input']).read_bytes() if 'input' in f else None
        expected = (folder/f['output']).read_bytes() if 'output' in f else b''
    if 'signal' in f:
        require(f['signal']=='TERM' and package=='programs/linux/signals','signal case')
        helper = out/'ready_signal'
        subprocess.run(['gcc','-std=c11','-static','-O2','-Wall','-Wextra','-Werror',
                        U/'standalone/ready_signal.c','-o',helper],check=True,timeout=60)
        p = run(helper,src=out,timeout=45)
    else:
        p = run(exe,f.get('arguments',['/tmp']),data=data,variables=f.get('variables'),
                limits=f.get('ulimits',()),timeout=45)
    code = f.get('status',0)
    require((p.returncode,p.stdout)==(code,expected),(p.returncode,p.stderr[:160],p.stdout[:80]))
    return f"PASS {key} {f['name']} {code} {len(expected)} {digest(expected)}"


def dependencies(f,folder,cc,src,libs,out):
    for path in libs.iterdir():
        if path.suffix!='.mir':
            shutil.copyfile(path,out/path.name)
    linked = {}

    def add(label,parent):
        if label.startswith(':'):
            path,name = parent,label[1:]
        else:
            require(label.startswith('//'),label)
            pkg,_,target = label[2:].partition(':')
            path = src/pkg
            name = target or path.name
        if name in linked:
            require(linked[name]==path,label)
            return name
        if path==src/'library'/name and name in LIBS:
            for dep in LIBS[name]:
                add('//library/'+dep,path)
        else:
            crate, = [v for _,v in declarations(path,'rattle_library') if v['name']==name]
            deps = list(dict.fromkeys([add('//library/core',path)]+
                                       [add(x,path) for x in crate.get('deps',[])]))
            root = str(source(path,crate,'lib').relative_to(src))
            for kind in ('interface','codegen-interface','object'):
                opts = ['--baseline'] if kind=='object' else []
                compile_step(cc,src,out,name,kind,[*opts,*flags(deps),root])
        linked[name] = path
        return name

    deps = list(dict.fromkeys([add('//library/core',folder)]+[add(x,folder) for x in f.get('deps',[])]))
    return deps,linked


def suite(cc,src,libs):
    keys = [line.split()[1] for line in (U/'evidence/090-native.txt').read_text().splitlines()
            if line.startswith('SKIP ')]
    require(len(set(keys))==len(keys)==84,'selection')
    passed = failed = 0
    for key in keys:
        with TemporaryDirectory() as folder:
            try:
                result = execute(key,cc,src,libs,Path(folder))
                passed += result.startswith('PASS ')
                print(result,flush=True)
            except Exception as e:
                print('FAIL',key,repr(e)[:260],flush=True)
                failed += 1
    print('passed',passed,'failed',failed,'excluded',len(keys)-passed-failed)
    require(failed==0 and passed==73,'unexpected coverage or failed cases')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    with TemporaryDirectory() as folder:
        suite(*prepare(parser.parse_args().archives,Path(folder)))
