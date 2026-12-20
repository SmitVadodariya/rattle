"""Check headroom inside a dedicated Ubuntu VM, including visible cgroup v2 limits."""
import json
import os
from pathlib import Path
import platform
import resource
import shutil
import sys

G = 1 << 30


def budgets(meminfo, cgroups, limit):
    stats = {x.split(':')[0]: int(x.split()[1])*1024 for x in meminfo.splitlines()
             if x.startswith(('MemAvailable:', 'SwapFree:'))}
    ram, swap = stats['MemAvailable'], stats['SwapFree']
    for folder in cgroups:
        for prefix in ('memory','memory.swap'):
            cap = folder/(prefix+'.max')
            if cap.exists() and cap.read_text().strip()!='max':
                free = max(0,int(cap.read_text())-int((folder/(prefix+'.current')).read_text()))
                if prefix=='memory':
                    ram = min(free,ram)
                else:
                    swap = min(free,swap)
    return ram,swap,limit


def groups():
    base = Path('/sys/fs/cgroup')
    for line in Path('/proc/self/cgroup').read_text().splitlines():
        if line.startswith('0::'):
            group = base/line[3:].lstrip('/')
            while group.is_relative_to(base):
                yield group
                group = group.parent


def blockers(ram,swap,limit,disk,experimental):
    problems = []
    if ram < 48*G and not (experimental and ram>=26*G and ram+swap>=56*G):
        problems.append('below guest memory target')
    if limit!=resource.RLIM_INFINITY:
        problems.append('finite address space limit')
    if disk < 20*G:
        problems.append('low disk headroom')
    return problems


def check(phase):
    ram,swap,limit = budgets(Path('/proc/meminfo').read_text(),groups(),
                             resource.getrlimit(resource.RLIMIT_AS)[0])
    free = shutil.disk_usage('.').free
    flags = next((x.split() for x in Path('/proc/cpuinfo').read_text().splitlines()
                  if x.startswith('flags')),[])
    experimental = os.getenv('ALLOW_GUEST_SWAP')=='1'
    problems = blockers(ram,swap,limit,free,experimental)
    if platform.machine()!='x86_64' or 'avx2' not in flags:
        problems.append('x86-64 with AVX2 needed')
    if phase=='start' and free<100*G:
        problems.append('start requires 100 GiB free disk')
    print(json.dumps(dict(phase=phase,available_GiB=round(ram/G,2),swap_free_GiB=round(swap/G,2),
                          swap_opt_in=experimental,disk_free_GiB=round(free/G,2),
                          cpus=len(os.sched_getaffinity(0)),avx2='avx2' in flags,blockers=problems)))
    return 2 if problems else 0


if __name__=='__main__':
    if sys.argv[1:] not in (['start'],['final']):
        sys.exit('usage: preflight.py start|final')
    sys.exit(check(sys.argv[1]))
