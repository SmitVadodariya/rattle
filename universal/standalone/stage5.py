"""089. Verify the sealed Stage 4 and 5 inputs and prepare Stage 5 regression tests."""
import argparse
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZipFile
from check_bootstrap import IMAGE, require, digest
from check_compilers import LIBS, U, compile_step, put, sources
from isolated import run

ZIPS = {
    4: (17356070789, '2a2e04985cff61597590f24cbd06e8996169e87b43b81a50c9d58ada544c9257'),
    5: (17356074679, '296aadda92b9371d75bcb51f642f4d8d1b000f59680c35b117fb8852aeb4c497'),
}
CC = 'f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0'
TREE = '95ba42e859cc4e83a1ec6f7f1cc87af7afaa302e04b66a37747d6e8551f241f4'


def verify(archives,tmp):
    shared = {'antt-musl-image','link-inputs.sha256','functional/results.tsv'}
    shared.update(f'functional/{case}.{ext}' for case in ('alias','unit') for ext in ('elf','stdout','stderr'))
    previous = None
    for stage,(number,pin) in ZIPS.items():
        path = archives/f'{number}.zip'
        require(digest(path.read_bytes())==pin,number)
        name = f'rattle-stage{stage}'
        with ZipFile(path) as z:
            names = shared | {name,f'stage{stage}-sha256.txt'}
            if stage==5:
                names.add('fixed-point-tree.sha256')
            require(sorted(z.namelist())==sorted(names),'inventory')
            data = z.read(name)
            require(digest(data)==CC and digest(z.read('antt-musl-image'))==IMAGE,name)
            require(z.read(f'stage{stage}-sha256.txt').decode().splitlines()==
                    [CC+'  '+name,IMAGE+'  antt-musl-image'],'sidecar')
            products = {p:digest(z.read(p)) for p in shared}
            if previous:
                require(products==previous,'shared files')
                tree = z.read('fixed-point-tree.sha256')
                require(digest(tree)==TREE,'tree digest')
                rows = dict(line.split('  ')[::-1] for line in tree.decode().splitlines())
                links = dict(line.split('  ')[::-1] for line in z.read('link-inputs.sha256').decode().splitlines())
                require(len(links)==209 and rows['rattle']==CC and
                        links=={k:v for k,v in rows.items() if k.endswith('.object')},'link manifest')
                require(set(rows)=={'rattle'}|{p[:-7]+'.'+k for p in links for k in
                       ('object','bodies','interface','codegen-interface')},'837 products')
                for case,code in [('alias',7),('unit',0)]:
                    exe = tmp/case
                    put(exe,z.read('functional/'+case+'.elf'),True)
                    p = run(exe)
                    require((p.returncode,p.stdout,p.stderr)==(code,b'',b''),case)
                print('837 manifest entries, 209 link hashes, shared files, alias and unit passed')
                put(tmp/name,data,True)
            previous = products
            print(number,len(names),pin,name,digest(data))
    return tmp/name


def flags(deps):
    return [v for dep in deps for k in ('interface','codegen-interface')
            for v in ('--'+k,f'/out/{dep}.{k}')]


def prepare(archives,tmp):
    cc = verify(archives,tmp)
    src = sources(archives,tmp)
    out = tmp/'libs'
    out.mkdir()
    pins = dict(line.split('  ')[::-1] for line in (U/'evidence/083-sha256.txt').read_text().splitlines())
    for lib,deps in LIBS.items():
        for kind in ('interface','codegen-interface','mir','object'):
            opts = ['--baseline'] if kind=='object' else []
            p = compile_step(cc,src,out,lib,kind,[*opts,*flags(deps),f'library/{lib}/src/lib.rt'])
            require(digest(p.read_bytes())==pins['baseline1/'+p.name],p.name)
        print('matched',lib,flush=True)
    return cc,src,out


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    with TemporaryDirectory() as folder:
        prepare(parser.parse_args().archives,Path(folder))
