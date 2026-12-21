#!/usr/bin/env python3
"""Replay the original physical-tested carrier without requiring an Actions download."""
from base64 import b64decode
from hashlib import sha256
from pathlib import Path
from verify import CASES,main as verdicts
import json,os,resource,sys
def need(x,m):
    if not x:raise RuntimeError(m)
def main(out,*runner):
    stage=Path(out);stage.mkdir()
    e=Path(__file__).resolve().parent/'evidence'/'v4-total'
    verified=json.loads((e/'native.json').read_text())
    need(set(verified)==set(CASES),'saved case set mismatch')
    for n in CASES:
        b=b64decode((e/f'{n}.elf.base64').read_bytes().rstrip(b'\n'),validate=True)
        need(sha256(b).hexdigest()==verified[n]['elf_sha256'],'saved ELF mismatch: '+n)
        to=stage/f'{n}.elf';to.write_bytes(b);to.chmod(0o500)
    for variant in ('original','mutant'):
        for kind in ('native','interpreter'):
            key=f'{variant}-{kind}.status'
            (stage/key).write_bytes((e/key).read_bytes())
    if runner:
        need(len(runner)==1 and Path(runner[0]).name in ('qemu-riscv64-static','qemu-riscv64'),'expected QEMU RV64 executable')
    else:
        need((os.uname().sysname,os.uname().machine)==('Linux','riscv64'),'direct replay requires Linux riscv64')
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    dest=stage/'replay.json'
    verdicts(stage,str(dest),*runner)
    need(json.loads(dest.read_text())==verified,'saved and current results disagree')
if __name__=='__main__':main(*sys.argv[1:])
