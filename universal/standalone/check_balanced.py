"""084. Feed the exact 073 scalar corpus to native Rattle programs."""
import argparse
from pathlib import Path
from random import Random
from struct import pack
from tempfile import TemporaryDirectory

from check_bootstrap import require, digest
from check_compilers import sources, compiler, compile_step, put, CRATES
from check_coverage import balanced, run as wasm
from isolated import run

MAIN = b"""
use std::io::Read;

fn main() {
    let mut input = std::io::stdin();
    for _ in 0..65536 {
        let mut row = [0u8; 8];
        input.read_exact(&mut row).unwrap();
        let a = u32::from_le_bytes([row[0], row[1], row[2], row[3]]);
        let b = u32::from_le_bytes([row[4], row[5], row[6], row[7]]);
        println!("{}", scalar(a, b));
    }
}
"""


def check(archives,tmp):
    src = sources(archives,tmp)
    body = (src/'scalar.rt').read_bytes().split(b'fn main() {')[0]+MAIN
    put(src/'balanced.rt',body)
    pairs = balanced(Random(73),8,32,1)
    data = b''.join(pack('<II',x,y) for x,y in pairs)
    outputs = [(x*y+y*y)&0xffffffff for x,y in pairs]
    expected = b''.join(pack('<I',v) for v in outputs)
    text = b''.join(b'%d\n'%v for v in outputs)
    require(len(pairs)==len({(x&255,y&255) for x,y in pairs})==65536,'coverage')
    require(digest(data)=='3f71d86dd7bb43e2dc13fc6c71eb46bf397c649d0828dfd6592e65f6747320a1','073 input')
    require(digest(expected)=='d18dbf472f528135ca9d94c51e960d8918c19ec65311569e729516ed247843b6','073 output')
    print('Generated driver',digest(body),'decimal reference',len(text),digest(text))
    for image in ['scalar.wasm','036/simd.wasm']:
        wasm(image,data,expected)
    compilers = {stage:compiler(archives,tmp,stage) for stage in (2,3)}
    for stage,name,flags in [(3,'dev3',[]),(2,'dev2',[]),(3,'optimized3',['-O3','--no-fallback'])]:
        out = tmp/name
        out.mkdir()
        args = ['--unproved','--threads','2',*flags]
        for crate,deps in CRATES.items():
            root = 'balanced.rt' if crate=='scalar' else f'library/{crate}/src/lib.rt'
            args.append(crate+'='+','.join([root,*deps]))
        exe = compile_step(compilers[stage],src,out,'scalar','build',args)
        result = run(exe,timeout=90,data=data)
        require((result.returncode,result.stderr,result.stdout)==(0,b'',text),
                (name,result.returncode,result.stderr[:180],result.stdout[:80]))
        print(name,digest(exe.read_bytes()),'matched 65536 rows')
        short = run(exe,timeout=90,data=data[:-1])
        require(short.returncode!=0 and short.stdout!=text and b'UnexpectedEof' in short.stderr,
                ('unexpected truncation result',short.returncode,short.stderr[:240]))
        print(name,'short input rejected with UnexpectedEof',short.returncode)
    require((tmp/'dev2/scalar.build').read_bytes()==(tmp/'dev3/scalar.build').read_bytes(),'dev disagreement')
    print('Stage 2 and 3 dev executables identical')


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('archives',type=Path)
    with TemporaryDirectory() as folder:
        check(parser.parse_args().archives,Path(folder))
