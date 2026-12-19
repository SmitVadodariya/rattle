"""Translate only the four-event fragments of 034 and check their full state sets."""
from itertools import zip_longest
from pathlib import Path
import json
import re
import subprocess
import sys


def litmus(arch, mode, asm):
    arm = arch == 'aarch64'
    head, tail = asm.strip().split('\nreader:\n')
    if not head.startswith('.text\nwriter:\n') or not head.endswith('\nret') or not tail.endswith('\nret'):
        raise ValueError('unexpected fragment')
    writer, reader = head.splitlines()[2:-1], tail.splitlines()[:-1]
    w, r = mode[1] == '1', mode[3] == '1'
    if arm:
        spec = (['str w2,[x0]', ('stlr' if w else 'str')+' w2,[x1]'],
                [('ldar' if r else 'ldr')+' w3,[x1]', 'ldr w4,[x0]'])
        prefix, init, obs = 'AArch64', '0:X0=x; 0:X1=y; 0:X2=1; 1:X0=x; 1:X1=y;', ('X3','X4')
        def convert(s):
            return s.upper()
    else:
        spec = (['sw a2,0(a0)'] + ['fence rw,w']*w + ['sw a2,0(a1)'],
                ['lw a3,0(a1)'] + ['fence r,rw']*r + ['lw a4,0(a0)'])
        prefix, init, obs = 'RISCV', '0:x10=x; 0:x11=y; 0:x12=1; 1:x10=x; 1:x11=y;', ('x13','x14')
        def convert(s):
            return re.sub(r'a([0-4])', r'x1\1', s)
    if (writer, reader) != spec:
        raise ValueError('instruction sequence disagrees with mode '+mode)
    lines = [prefix+' MP'+mode, '{', init, '}', 'P0 | P1 ;']
    lines += [convert(a)+' | '+convert(b)+' ;' for a,b in zip_longest(writer,reader,fillvalue='')]
    lines.append('exists (1:%s=1 /\\ 1:%s=0)' % obs)
    return '\n'.join(lines)+'\n', obs


def verify(output, mode, regs, oracle):
    expected = {'0,0','0,1','1,1'} | ({'1,0'} if mode != 'W1R1' else set())
    if set(oracle) != expected:
        raise ValueError('unexpected model 034 outcome set')
    lines = output.splitlines()
    header = [i for i,s in enumerate(lines) if s.startswith('States ')]
    if len(header) != 1 or lines[header[0]] != 'States '+str(len(expected)):
        raise ValueError('wrong state count')
    states = set()
    for s in lines[header[0]+1:header[0]+1+len(expected)]:
        pairs = re.findall(r'1:(\w+)=([01]);', s)
        values = dict(pairs)
        if len(pairs)!=2 or set(values)!=set(regs):
            raise ValueError('bad state '+s)
        states.add(','.join(values[k] for k in regs))
    verdict = 'Sometimes' if '1,0' in expected else 'Never'
    observations = [s.split()[1:3] for s in lines if s.startswith('Observation ')]
    if states != expected or observations != [['MP'+mode,verdict]]:
        raise ValueError((states, observations))
    return sorted(states)


def main(exe, lib):
    src, dst = Path('evidence/034'), Path('evidence/mp-herd')
    dst.mkdir(exist_ok=True)
    model = json.loads((src/'orders.json').read_text())
    results = {}
    for arch, cat in [('aarch64','aarch64.cat'),('riscv64','riscv.cat')]:
        for bits in ('00','01','10','11'):
            mode = 'W'+bits[0]+'R'+bits[1]
            key = arch+'-'+bits
            asm = (src/(key+'.s')).read_text()
            test, regs = litmus(arch, mode, asm)
            path = dst/(key+'.litmus')
            path.write_text(test)
            run = subprocess.run([exe,'-I',lib,'-model',cat,str(path)],text=True,
                                 capture_output=True,timeout=30)
            (dst/(key+'.txt')).write_text(run.stdout+run.stderr)
            print(test,run.stdout,run.stderr,flush=True)
            run.check_returncode()
            results[key] = verify(run.stdout, mode, regs, model[mode])
            # Changing just the reported observation must invalidate the result.
            altered = run.stdout.replace('Never','Sometimes') if bits=='11' else run.stdout.replace('Sometimes','Never')
            try:
                verify(altered,mode,regs,model[mode])
            except ValueError:
                pass
            else:
                raise ValueError('mutated verdict survived')
    (dst/'results.json').write_text(json.dumps(results,indent=2)+'\n')
    print('mp-herd all eight state sets matched and eight inverted verdicts were rejected',results)


if __name__ == '__main__':
    main(*sys.argv[1:])
