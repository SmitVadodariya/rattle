"""080. Replay the full standard-library fixture and Stage 4 core on Linux x86-64."""
import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from check_bootstrap import COMPILERS, HERE, RECEIPT, archive, digest, require, verify
from isolated import run

U = HERE.parent
LIBS = {
    'core': (), 'os': ('core',), 'access': ('core','os'), 'heap': ('core','access','os'),
    'global': ('core',), 'alloc': ('core','global'),
    'std': ('core','access','alloc','global','heap','os'),
}
CRATES = {**LIBS, 'scalar': ('core','std')}
SOURCE = '710dbe4f7b13fa5c00193243ff2118a5b16d933024f6aff2fa1943dd6350006f'
EXPECTED = '9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da'


def put(path, data, executable=False):
    path.parent.mkdir(parents=True,exist_ok=True)
    with path.open('xb') as f:
        f.write(data)
    path.chmod(0o555 if executable else 0o444)


def compiler(archives, tmp, stage):
    identifier = {1:17331508346, 2:17335778447, 3:17352727143}[stage]
    with archive(archives,identifier) as z:
        data = z.read('stage1/bootstrap' if stage==1 else f'rattle-stage{stage}')
    require(digest(data)==COMPILERS[stage], 'compiler digest')
    path = tmp/f'cc{stage}'
    put(path,data,True)
    return path


def sources(archives, tmp, proofs=False):
    # This snapshot materialized Git symlinks. Only use the pinned Rattle and model inputs.
    prefixes = ('rattle/library/', 'rattle/tests/main/', 'rattle/tests/arrays/', 'rattle/tests/library/', 'rattle/tests/language/',
                'rattle/tests/programs/', 'rattle/tests/dialect/accepted/',
                'rattle/tests/first_programs/', 'rattle/compiler/cli/rattle/profile.txt')
    if proofs:
        prefixes += ('rattle/logic/', 'rattle/antt/', 'rattle/bazel/', 'rattle/bootstrap/',
                     'x86-model/x86/antt/', 'x86-model/x86-user/antt/')
    with archive(archives,17317659395) as wrapper:
        meta = json.loads(wrapper.read('source.zip.json'))
        row, = [a for a in RECEIPT['artifacts'] if a['id']==17317659395]
        require(meta['commit']==row['revision'],'source revision')
        with ZipFile(BytesIO(wrapper.read('source.zip'))) as z:
            names = z.namelist()
            require(len(set(names))==len(names) and set(names)==set(meta['hashes']),'source inventory')
            for name in names:
                if not name.startswith(prefixes):
                    continue
                require('..' not in Path(name).parts,'source path')
                content = z.read(name)
                require(digest(content)==meta['hashes'][name],name)
                put(tmp/name,content)
    src = tmp/'rattle'
    data = (U/'fixtures/scalar/src/main.rt').read_bytes()
    require(digest(data)==SOURCE,'fixture drift')
    put(src/'scalar.rt',data)
    return src


def compile_step(cc, src, out, name, step, args):
    cmd = [step,'--library-crates',','.join(LIBS),'--crate-name',name,
           '--output',f'/out/{name}.{step}',*args]
    result = run(cc,cmd,src,out,timeout=600)
    if result.returncode:
        raise RuntimeError((name,step,result.returncode,result.stderr[:1500]))
    path = out/f'{name}.{step}'
    require(path.is_file() and not path.is_symlink() and path.stat().st_size, str(path))
    return path


def compare(label, data, tmp):
    require(len(data)==704099 and digest(data)==EXPECTED,label)
    stdout = tmp/f'{label}.stdout'
    put(stdout,data)
    for check in ('research/040-compare-scalar.cjs','evidence/044-check.cjs',
                  'evidence/check-scalar-stdout.cjs'):
        subprocess.run(['node',U/check,stdout],cwd=U.parent,stdout=subprocess.PIPE,check=True,timeout=60)
    print(label,'65585 rows',len(data),'bytes',digest(data),'three comparators passed',flush=True)


def execute(label, exe, tmp):
    result = run(exe,timeout=60)
    require(result.returncode==0 and not result.stderr, (label,result.stderr[:250]))
    print(label,'ELF',exe.stat().st_size,digest(exe.read_bytes()),flush=True)
    compare(label,result.stdout,tmp)


def baseline(cc, src, out, *, saved_libraries):
    for name,deps in CRATES.items():
        if saved_libraries and name!='scalar':
            continue  # use the original Stage 1 library products sealed by the Stage 2 job
        root = 'scalar.rt' if name=='scalar' else f'library/{name}/src/lib.rt'
        flags = [v for dep in deps for k in ('interface','codegen-interface')
                 for v in ('--'+k, f'/out/{dep}.{k}')]
        kinds = ['mir','object'] if name=='scalar' else ['interface','codegen-interface','mir','object']
        for k in kinds:
            args = (['--baseline'] if k=='object' else []) + flags + [root]
            compile_step(cc,src,out,name,k,args)
    return compile_step(cc,src,out,'scalar','link',['--unproved',*[f'/out/{c}.object' for c in CRATES]])


def replay(archives,tmp,interpret):
    verify(archives)
    src = sources(archives,tmp)
    compilers = {stage:compiler(archives,tmp,stage) for stage in COMPILERS}
    for stage,cc in compilers.items():
        smoke = run(cc,timeout=30)
        require(smoke.returncode==1 and not smoke.stdout and smoke.stderr.startswith(b'usage: rattle '),
                ('CLI',stage))
    print('Three isolated CLI smoke checks returned expected usage and exit 1')
    with archive(archives,17353556972) as z:
        for name,code in [('alias',7),('unit',0)]:
            exe = tmp/(name+'.elf')
            put(exe,z.read(exe.name),True)
            p = run(exe,timeout=45)
            require((p.returncode,p.stdout,p.stderr)==(code,b'',b''),name)
            print('Stage 3 archived',name,'exit',code,'empty streams')

    first,third = tmp/'first',tmp/'third'
    third.mkdir()
    with archive(archives,17333158143) as outer, ZipFile(BytesIO(outer.read('slice-4.zip'))) as z:
        for crate in LIBS:
            for kind in ('interface','codegen-interface','object'):
                name = f'{crate}.{kind}'
                put(first/name,z.read(name))
    for stage,out in [(1,first),(3,third)]:
        exe = baseline(compilers[stage],src,out,saved_libraries=(stage==1))
        execute(f'baseline{stage}',exe,tmp)
    for entry in first.iterdir():
        require(entry.read_bytes()==(third/entry.name).read_bytes(),entry.name)
    require(len(list(first.iterdir()))==24,'baseline inventory')
    print('Stage 1 and 3 matched 21 library products plus scalar MIR, object and linked ELF')
    print('scalar MIR',digest((third/'scalar.mir').read_bytes()))
    if interpret:
        args = ['interpret','--crate-name','scalar','--max-interpreted-steps','3000000000',
                '--output','/out/result.txt',*[f'/out/{c}.mir' for c in CRATES]]
        p = run(compilers[3],args,src,third,timeout=900)
        require(p.returncode==0 and not p.stderr and (third/'result.txt').read_bytes()==b'returned 0\n',
                ('MIR execution',p.stderr[:250]))
        compare('interpreted3',p.stdout,tmp)

    for stage,kind,opts in [(2,'dev',[]),(3,'dev',[]),(3,'optimized',['-O3','--no-fallback'])]:
        args = ['--unproved','--threads','2',*opts]
        for name,deps in CRATES.items():
            root = 'scalar.rt' if name=='scalar' else f'library/{name}/src/lib.rt'
            args.append(name+'='+','.join([root,*deps]))
        out = tmp/f'{kind}{stage}'
        out.mkdir()
        exe = compile_step(compilers[stage],src,out,'scalar','build',args)
        execute(out.name,exe,tmp)
    require((tmp/'dev2/scalar.build').read_bytes()==(tmp/'dev3/scalar.build').read_bytes(),'dev mismatch')
    print('Stage 2 and 3 dev executables identical')

    core = tmp/'core'
    core.mkdir()
    with archive(archives,17354021316) as z:
        profile = 'compiler/cli/rattle/profile.txt'
        require(z.read('profile.sha256').decode()==digest((src/profile).read_bytes())+'  '+profile+'\n',
                'optimizer profile')
        for k in ('interface','codegen-interface','bodies','object'):
            args = ['library/core/src/lib.rt'] if k!='object' else ['-O3','--profile',profile,'/out/core.bodies']
            path = compile_step(compilers[3],src,core,'core',k,args)
            require(path.read_bytes()==z.read('core-products/'+path.name),k)
            print('Rebuilt',path.name,digest(path.read_bytes()),flush=True)


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    parser.add_argument('--interpret',action='store_true')
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        replay(args.archives,Path(folder),args.interpret)
