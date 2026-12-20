"""095. Expand pinned BUILD comprehensions without running the BUILD files."""
import argparse
import ast
from pathlib import Path
from tempfile import TemporaryDirectory
from stage5 import digest, prepare, require, run
from stage5_extra import dependencies, application


def expand(folder):
    tree = ast.parse((folder/'BUILD.bazel').read_text())
    env = {'PANICKED':132,'OVERFLOWED':133}

    def val(x):
        if isinstance(x,ast.Constant):
            return x.value
        if isinstance(x,ast.Name):
            return env[x.id]
        if isinstance(x,(ast.List,ast.Tuple)):
            return [val(v) for v in x.elts]
        if isinstance(x,ast.Dict):
            return {val(k):val(v) for k,v in zip(x.keys,x.values)}
        if isinstance(x,ast.BinOp) and isinstance(x.op,ast.Add):
            return val(x.left)+val(x.right)
        if isinstance(x,ast.BinOp) and isinstance(x.op,ast.Mod):
            return val(x.left)%val(x.right)
        if isinstance(x,ast.Subscript):
            return val(x.value)[val(x.slice)]
        if isinstance(x,ast.Call):
            args = [val(z) for z in x.args]
            if isinstance(x.func,ast.Name) and x.func.id=='glob':
                omitted = {p for k in x.keywords if k.arg=='exclude' for p in val(k.value)}
                return sorted({p.name for pat in args[0] for p in folder.glob(pat)}-omitted)
            if isinstance(x.func,ast.Attribute) and x.func.attr in ('items','split','rpartition','removesuffix','get'):
                return getattr(val(x.func.value),x.func.attr)(*args)
        raise ValueError(ast.dump(x)[:200])

    for node in tree.body:
        if isinstance(node,ast.Assign) and node.targets[0].id in ('DEPS','_LIMITS'):
            env[node.targets[0].id] = val(node.value)
        if not isinstance(node,ast.Expr):
            continue
        comp = node.value if isinstance(node.value,ast.ListComp) else None
        call = comp.elt if comp else node.value
        if not isinstance(call,ast.Call) or not isinstance(call.func,ast.Name):
            continue
        rule = call.func.id
        if rule!='errors_test' and not (comp and rule=='program_test'):
            continue
        if comp:
            gen, = comp.generators
            require(not gen.ifs,'conditional selection')
            names = val(gen.iter)
        else:
            names = [None]
        for item in names:
            if comp:
                if isinstance(gen.target,ast.Name):
                    env[gen.target.id] = item
                else:
                    env.update((k.id,v) for k,v in zip(gen.target.elts,item,strict=True))
            yield rule,{k.arg:val(k.value) for k in call.keywords
                        if k.arg in ('name','root','output','src','deps','status','ulimits','expected','const_eval','axioms')
                        and (k.arg!='const_eval' or rule=='errors_test')}


def suite(cc,src,libs):
    failed = 0
    totals = {}
    for build in sorted((src/'tests').rglob('BUILD.bazel')):
        folder = build.parent
        package = str(folder.relative_to(src/'tests'))
        for rule,f in expand(folder):
            totals[rule] = totals.get(rule,0)+1
            key = package+':'+f['name']
            if 'axioms' in f:
                print('SKIP',key,'requires separate proof/foreign configuration')
                continue
            with TemporaryDirectory() as d:
                out = Path(d)
                try:
                    if rule=='program_test':
                        print(application(package,key,f,folder,cc,src,libs,out),flush=True)
                    else:
                        deps,_ = dependencies(f,folder,cc,src,libs,out)
                        const = f.get('const_eval',True)
                        args = ['object','--baseline'] if const else ['interface']
                        args += ['--crate-name','app','--output','/dev/null']
                        for kind in (['interface','codegen-interface'] if const else ['interface']):
                            for label in f['deps']:
                                dep = label.split('/')[-1].split(':')[-1]
                                require(dep in deps,dep)
                                args += ['--'+kind,f'/out/{dep}.{kind}']
                        source = folder/f['src']
                        p = run(cc,[*args,source.name],source.parent,out,timeout=90)
                        expected = (folder/f['expected']).read_bytes()
                        require(p.returncode==1 and p.stderr==expected,(p.returncode,p.stderr[:100]))
                        print('REJECT',key,digest(expected),flush=True)
                except Exception as e:
                    failed += 1
                    print('FAIL',key,repr(e)[:230],flush=True)
    require(totals=={'errors_test':77,'program_test':112},totals)
    require(not failed,failed)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    with TemporaryDirectory() as folder:
        suite(*prepare(parser.parse_args().archives,Path(folder)))
