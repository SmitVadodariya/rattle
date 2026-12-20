"""081. Reproduce the generated scalar obligation, proof, typing and two rejection tests."""
import argparse
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

from check_bootstrap import archive, digest, require
from check_compilers import U, compiler, sources, put, compile_step
from isolated import run


def libraries(src, out, archives):
    # Generate the locked x86 call table exactly as in the pinned bootstrap.
    script = src/'bootstrap/steps.sh'
    require(digest(script.read_bytes())=='ffd8228d6c60a5ce878bd5f1def279b7d68f07f0bb25121321d05d70961c1917',
            'bootstrap script')
    subprocess.run(['bash','-ec','source bootstrap/steps.sh; write_call_table build/call-table/src'],
                   cwd=src,env={'PATH':'/usr/bin:/bin','LC_ALL':'C'},stdin=subprocess.DEVNULL,
                   check=True,timeout=60)
    with archive(archives,17331508346) as z:
        pinned = z.read('compiler/proving/logic-hashes/src/lib.rt').decode().split('"')[1]
    antt = dict(re.findall(r'name = "(\w+)",\n    folder = "([^"]+)"',
                           (src/'antt/BUILD.bazel').read_text()))
    order = re.findall(r'"//(logic/[^"]+|antt:\w+)": "(\w+)"',
                       (src/'bazel/BUILD.bazel').read_text())
    lines = []
    args = ['--logic-hashes','/out/logic.hashes']
    for path, name in order:
        if name=='RattleLinuxHost':
            break
        if path.startswith('antt:'):
            path = 'antt/'+antt[path.split(':')[1]]
        if name=='RattleCallTable':
            path = 'build/call-table'
        root = src/path/'src'
        files = sorted(str(p.relative_to(root)) for p in root.rglob('*.antt'))
        require(files,name)
        data = b''.join((root/p).read_bytes()+b'\0' for p in files)
        pin = digest(len(data).to_bytes(8,'little')+data)
        lines.append(' '.join([name,pin,*files])+'\n')
        args += ['--logic',f'{name}={path}/src']
    require(len(lines)==41 and len(pinned.splitlines())==37 and ''.join(lines[:37])==pinned,
            'logic source mismatch')
    put(out/'logic.hashes',''.join(lines).encode())
    print('37 compiler logic hashes and module lists matched, 41 libraries supplied')
    return args


def check(archives,tmp,stage=3):
    if stage==5:
        from stage5 import verify
        cc = verify(archives,tmp)
    else:
        cc = compiler(archives,tmp,3)
    src = sources(archives,tmp,proofs=True)
    out = tmp/'products'
    out.mkdir()
    candidate = U/'fixtures/scalarcheck'
    body = (candidate/'src/lib.rt').read_bytes()
    expr = b'a.wrapping_add(b).wrapping_mul(b)'
    require(body.count(expr)==1 and (src/'scalar.rt').read_bytes().count(expr)==1,'body drift')
    require(b'#[total]' in body and b'((a + b) * b) % 4294967296' in body,'contract drift')
    put(src/'scalarcheck.rt',body)
    put(src/'changed.rt',body.replace(expr,b'a.wrapping_add(b).wrapping_mul(a)'))
    put(src/'proofs/Lib.antt',(candidate/'proofs/Lib.antt').read_bytes())
    put(src/'automatic.antt',b'pub from Rattle.core.specs.Lemmas.Auto use auto as default_tactic\n')
    logic = libraries(src,out,archives)

    def step(args,expected_error=()):
        p = run(cc,args,src,out,timeout=1600)
        stderr = p.stderr.decode(errors='replace')
        if expected_error:
            require(p.returncode==1 and all(s in stderr for s in expected_error),stderr[:1200])
            print(args[0],args[4],'rejected as expected',*expected_error)
        else:
            require(p.returncode==0,stderr[:1200])
            path = out/Path(args[4]).name
            require(path.exists(),args[4])
            print(args[0],args[2],'exit 0',digest(path.read_bytes()) if path.is_file() else 'cache')

    for kind in ('interface','codegen-interface'):
        compile_step(cc,src,out,'core',kind,['library/core/src/lib.rt'])
    step(['logic','--crate-name','checked_logic','--output','/out/logic','--threads','3',*logic])
    common = ['--threads','2',*logic,'--checked-logic','/out/logic']
    specs = []
    for folder in ('specs','proofs'):
        root = src/'library/core'/folder
        for path in sorted(root.rglob('*.antt')):
            name = str(path.relative_to(root))
            if folder=='proofs':
                if name!='Impls.antt' and not name.startswith('Impls/'):
                    continue
                name = '../proofs/'+name
            specs += ['--antt',name+'='+str(path.relative_to(src))]
    step(['contracts','--crate-name','core','--output','/out/core.contracts','--library-crates',
          'core',*common,'--max-type-depth','2','--untracked',*specs,'library/core/src/lib.rt'])
    dependencies = ['--contracts','/out/core.contracts']
    def theorem(name,proof,source,errors=()):
        step(['theorem','--crate-name','scalarcheck','--output','/out/'+name+'.theorem',
              *common,'--untracked','--interface','/out/core.interface',
              '--codegen-interface','/out/core.codegen-interface',*dependencies,
              '--antt','Lib.antt='+proof,source],errors)
    theorem('automatic','automatic.antt','scalarcheck.rt',('goal returns','scalar-returns-goal'))
    theorem('scalarcheck','proofs/Lib.antt','scalarcheck.rt')
    step(['typing','--crate-name','scalarcheck','--output','/out/scalarcheck.typing',
          *common,*dependencies,'/out/scalarcheck.theorem'])
    theorem('wrong_factor','proofs/Lib.antt','changed.rt',('proofs/Lib.antt','known.args.a','known.args.b'))
    print(f'Stage {stage} checked the scalar library theorem and typing against core contracts.')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    parser.add_argument('--stage',type=int,choices=[3,5],default=3)
    args = parser.parse_args()
    with TemporaryDirectory() as folder:
        check(args.archives,Path(folder),args.stage)
