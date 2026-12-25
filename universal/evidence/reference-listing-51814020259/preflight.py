#!/usr/bin/env python3
"""Bounded reference-input provenance gate; does not execute the listing or perform a proof."""
import argparse, hashlib, json, os, subprocess, tarfile, zipfile
from pathlib import Path
from verify_original import verify, PIN, MEMBERS, require, digest

def run(args, cwd, **kw):
    return subprocess.run(args, cwd=cwd, check=True, **kw)

def sha(path):
    with path.open('rb') as f:
        return digest(f)

def main():
    p=argparse.ArgumentParser()
    for key in ('source','archive','out'):
        p.add_argument(key, type=Path)
    a=p.parse_args(); src=a.source.resolve(strict=True); out=a.out.resolve(); out.mkdir(exist_ok=False)
    r=src/'rattle'; archive=a.archive.resolve(strict=True)
    origin=verify(archive)
    require(run(['git','rev-parse','HEAD'], src, capture_output=True,text=True).stdout.strip()==PIN,'source pin')
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],src)
    require(not (r/'build').exists(), 'fresh checkout required')
    with zipfile.ZipFile(archive) as z:
        for key in MEMBERS:
            if not key.startswith('stage0/'):continue
            dest=r/key.removeprefix('stage0/'); dest.parent.mkdir(parents=True,exist_ok=True)
            with dest.open('xb') as f, z.open(key) as s:
                while block:=s.read(262144): f.write(block)
            require(sha(dest)==MEMBERS[key][1],f'restore: {key}')
    # The compiler binary is intentionally not executable in this metadata-only test.
    (r/'build/cargo/release/antt').chmod(0o444)
    run(['bash','bootstrap/recheck/without-antt.sh','build/without-antt'],r)
    # The source ordering and root/dependency functions belong to the pinned upstream.
    bash='''set -euo pipefail
source bootstrap/steps.sh
for crate in $(crates "$1"); do
  printf "%s\\t%s\\t%s" "$crate" "$(name "$crate")" "$(root "$crate")"
  for dep in $(dependencies "$crate"); do printf "\\t%s" "$(name "$dep")"; done
  printf "\\n"
done'''
    info={}; files={}
    for mode in ('listing','verified'):
        output=run(['bash','-c',bash,'capture','compiler/cli/'+mode],r,capture_output=True,text=True).stdout
        seen=set(); rows=[]
        for line in output.splitlines():
            label,name,path,*deps=line.split('\t')
            require(name and name not in seen and all(dep in seen for dep in deps),'dependency order/identity: '+line)
            seen.add(name)
            if mode=='listing' and path.startswith('compiler/antt/src/'): path='build/without-antt/'+path.removeprefix('compiler/antt/src/')
            root=r/path; canonical=root.resolve(strict=True); require(canonical.is_relative_to(r) and canonical.is_file(),'nonlocal or missing root')
            # mir.sh archives the lexical dirname(root), even when lib.rt is a symlink to a different source tree.
            for path0 in root.parent.rglob('*.rt'):
                require(path0.is_file() and path0.resolve(strict=True).is_relative_to(r),'nonlocal source')
                key=path0.relative_to(r).as_posix()
                if key not in files: files[key]=sha(path0)
            rows.append(dict(label=label,name=name,path=path,resolved_root=canonical.relative_to(r).as_posix(),deps=deps,root_sha256=sha(root)))
        require(rows[0]['name']=='core' and rows[-1]['label']=='compiler/cli/'+mode,'crate endpoints')
        info[mode]=rows
    require(len(info['listing'])==79,'different listing input count than observed previous checkpoint')
    temp=Path(os.environ['RUNNER_TEMP'])
    capture=temp/'capture-reference-input-only.sh'; tap=temp/'verified-source-input.tar'; args=temp/'reference-mir-args.bin'
    capture.write_text('#!/bin/bash\nset -euo pipefail\nprintf "%s\\0" "$@" > "$CAPTURE_ARGS"\nulimit -f 131072\ncat > "$CAPTURE_TAR"\n')
    capture.chmod(0o700)
    # mir.sh builds its own actual tar and argv. The tap records them and never runs the absent compiler.
    require(not (r/'build/listing').exists(),'unplanned listing')
    run(['bash','bootstrap/recheck/mir.sh',str(r/'build/listing'),'compiler/cli/verified'],r,
        env={**os.environ,'RUN_UNDER':str(capture),'THREADS':'1','CAPTURE_ARGS':str(args),'CAPTURE_TAR':str(tap)})
    got=args.read_bytes().decode().split('\0'); require(got[-1]=='','incomplete argv'); got=got[:-1]
    expected=[str(r/'build/listing'),'mir','--threads','1','--library-crates','core,os,access,heap,global,alloc,std']+[
        x['name']+'='+x['path']+''.join(','+d for d in x['deps']) for x in info['verified']]
    require(got==expected,'original mir.sh arguments differ')
    expected_files={f.relative_to(r).as_posix() for row in info['verified'] for f in (r/row['path']).parent.rglob('*.rt')}
    seen=set(); member_count=0
    with tarfile.open(tap,mode='r|') as t:
        for m in t:
            require(m.name in expected_files and m.isfile(),'unexpected actual tar member: '+m.name)
            with t.extractfile(m) as f: require(digest(f)==files[m.name],'tar member differs: '+m.name)
            seen.add(m.name); member_count+=1
    require(seen==expected_files,'missing actual tar members')
    (out/'crate-closures.json').write_text(json.dumps(info,indent=1)+'\n')
    (out/'source-files.sha256').write_text(''.join(f'{val}  {key}\n' for key,val in sorted(files.items())))
    (out/'mir-arguments.json').write_text(json.dumps(got[1:],indent=1)+'\n')
    rsum=dict(predecessor=origin, listing_crates=len(info['listing']),verified_crates=len(info['verified']),
              union_rt_paths=len(files),actual_mir_tar_members=member_count,actual_mir_tar_unique_paths=len(seen),
              exact_this_run_tar_bytes=tap.stat().st_size,exact_this_run_tar_sha256=sha(tap),source_pin=PIN,
              final_listing_available=False,compiler_invoked=False,mir_emitted=False,proof_checked=False)
    (out/'readback.json').write_text(json.dumps(rsum,indent=2)+'\n'); print(json.dumps(rsum,sort_keys=True))

if __name__=='__main__': main()
