#!/usr/bin/env python3
"""Exercise the real post-layout assembler checkpoint on one upstream ordinary reference fixture."""
import argparse
import hashlib
import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tarfile
import time
import zipfile
from pathlib import Path

BASE = "3237c1496bb7566637d2bacf51c67d8c984d4e56"
FIRST = "verified-listing-inputs-51814020259-1.zip"
FIRST_SHA = "7e4f461968110c4f51e18db7f11852c17668647e93156459d82ae1c2efd8912a"
BOOT_ZIP_MEMBERS = {
"build/cargo/release/antt":"7a3639ac3fb5735481b003f3059294482254b891d8e72e25babe9c7e62a8f889",
"build/compiler/backend/abi/tables/listings/src/lib.rt":"2a5acb1debb093a7256479eb12e43102df1d85501e24e9b339b794a7b73a36c5",
"build/compiler/proving/logic-hashes/src/lib.rt":"180242328fc02ecc609820d0ad91d9f233a0bc90dbd76f1bfc8dd5a33c72cf61",
"build/compiler/cli/source-hash/src/lib.rt":"0e92310cc98ea6b5630f5d78793fa0ecbf5cb9357672d3daf4491f361fc95bf2",
}
FIXTURE = "reference/tests/programs/program/constant_calls_core.rt"
CAP_CONTENT = 768*1024**2
CAP_COMPRESSED = 96*1024**2
PIECE_LOOP = 'seq 0 $(($(cat Count) - 1)) | each piece\n'
CHECKER_MARK = 'echo "piece_count Layout" | evaluate Count ℕ Layout\n'
JOIN_MARK = 'for ((index = 0; index < $(cat Count); index++)); do\n'
FINAL_CHECK_MARK = "# The functions that weren't compiled."
CORE_OPTS = ("JOBS", "JOB_MEMORY", "ANTT", "ANTT_CACHE_DIR", "SKIPPED", "UNCOMPILED")

def must(ok,msg):
    if not ok: raise ValueError(msg)
def sha(path):
    with path.open('rb') as f: return hashlib.file_digest(f,'sha256').hexdigest()
def save_json(path,obj):
    path.write_text(json.dumps(obj,indent=2,sort_keys=True)+'\n')
def run(cmd,cwd,env=None,log=None):
    if not log:
        return subprocess.run(cmd,cwd=cwd,env=env,check=True)
    with log.open('xb') as stream:
        started = time.monotonic()
        with subprocess.Popen(cmd,cwd=cwd,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT) as p:
            for line in p.stdout:
                stream.write(line);stream.flush()
                if re.match(rb'(syntax:|names:|MIR:|survey:|code:|checkpoint files=|not compiled:|error:)',line):
                    print(line.decode(errors='replace').rstrip(),flush=True)
            p.wait()
    print(f'{log.name}: exit={p.returncode}, seconds={time.monotonic()-started:.2f}',flush=True)
    if p.returncode:
        print(log.read_text(errors='replace')[-6000:],flush=True)
        raise subprocess.CalledProcessError(p.returncode,cmd)

def path_manifest(directory, *, links=False, source=None):
    result={}; total=0
    for f in sorted(directory.rglob('*')):
        n=f.relative_to(directory).as_posix(); st=f.lstat(); mode=stat.S_IMODE(st.st_mode)
        if stat.S_ISDIR(st.st_mode):
            # tar writer uses individual directories and files only, preserving their modes.
            result[n]={"type":"dir","mode":mode}
        elif stat.S_ISREG(st.st_mode):
            total+=st.st_size
            must(total<=CAP_CONTENT,'checkpoint exceeds bounded content size')
            result[n]={"type":"file","mode":mode,"size":st.st_size,"sha":sha(f)}
        elif stat.S_ISLNK(st.st_mode) and links:
            target=f.resolve(strict=True)
            must(target.is_relative_to(source) and target.is_file(),'external/non-file mount: '+n)
            result[n]={"type":"link","value":str(f.readlink()),"resolved_sha":sha(target)}
        else: raise ValueError("unexpected checkpoint path: "+n)
    return result,total

def pack(root,out):
    manifest,total=path_manifest(root)
    print(f'checkpoint files={len(manifest)} bytes={total}',flush=True)
    save_json(out/'manifest.json',manifest)
    tmp=out/'work.tar.gz.part'
    # Flat exact member enumeration; no recursive symlink following or archive aliases.
    with tarfile.open(tmp,'w:gz',compresslevel=3,format=tarfile.PAX_FORMAT) as t:
        for name in manifest: t.add(root/name,arcname=name,recursive=False)
    must(tmp.stat().st_size<=CAP_COMPRESSED,'compressed checkpoint exceeds transfer bound')
    tmp.rename(out/'work.tar.gz')
    return manifest

def unpack(inp, dest):
    expect=json.loads((inp/'manifest.json').read_text()); dest.mkdir()
    seen=set(); bytes_written=0
    with tarfile.open(inp/'work.tar.gz','r|gz') as t:
        for m in t:
            name=m.name.rstrip('/')
            must(name in expect and name not in seen,'unexpected/duplicate tar member '+name)
            must(not name.startswith('/') and not any(x in ('', '.', '..') for x in name.split('/')),'unsafe member name')
            row=expect[name]
            p=dest/name; must(p.is_relative_to(dest),'unsafe member destination')
            if row['type']=='dir':
                must(m.isdir(),'not a directory: '+name)
                p.mkdir(exist_ok=True)
            else:
                must(row['type']=='file' and m.isfile() and m.size==row['size'],'wrong member shape: '+name)
                bytes_written+=m.size; must(bytes_written<=CAP_CONTENT,'restore cap')
                with t.extractfile(m) as f,p.open('xb') as out:
                    shutil.copyfileobj(f,out,1024*1024)
            p.chmod(row['mode']);seen.add(name)
    must(seen==set(expect),'missing checkpoint paths')
    actual,_=path_manifest(dest)
    must(actual==expect,'restored work manifest differs')
    return actual

def mounts(r):
    return {d:path_manifest(r/'build'/d,links=True,source=r.parent)[0] for d in ['mounts','x86-model','call-table']}

def bootstrap(r,original):
    must(sha(original)==FIRST_SHA,'wrong bootstrap artifact')
    with zipfile.ZipFile(original) as z:
        for p,h in BOOT_ZIP_MEMBERS.items():
            dest=r/p; dest.parent.mkdir(parents=True,exist_ok=True)
            with z.open('stage0/'+p) as f,dest.open('xb') as o: shutil.copyfileobj(f,o,262144)
            must(sha(dest)==h,'bootstrap hash: '+p)
    (r/'build/cargo/release/antt').chmod(0o755)
    run(['bash','reference/mounts/generate.sh','--check'],r)
    run(['bash','bootstrap/mounts/generate.sh'],r)
    inp=r/'build/reference-fixture-input'
    inp.mkdir()
    shutil.copyfile(r/FIXTURE,inp/'main.rt')
    must(sha(inp/'main.rt')==sha(r/FIXTURE),'upstream fixture mismatch')
    (inp/'crates').write_text(f'core {r}/library/core/src/lib.rt\nfixture {inp}/main.rt core\n')
    return inp

def env_for(r):
    env={k:v for k,v in os.environ.items() if k not in ['ANTT','TIME','MAX_TYPE_DEPTH','SEARCH_DEPTH','MAX_MACRO_DEPTH','SOURCE_BYTES','BATCH','BATCH_BYTES','RUN_UNDER']}
    env.update(LC_ALL='C',JOBS='2',JOB_MEMORY='4',ANTT=str(r/'build/cargo/release/antt'),
               ANTT_CACHE_DIR=str(r/'build/reference-fixture-cache'),SKIPPED=str(r/'bootstrap/skipped'),
               UNCOMPILED=str(r/'bootstrap/uncompiled'),WORK=str(r/'build/reference-fixture-work'))
    return env

def complete(r,work,binary,out):
    count=int((work/'Count').read_text().strip())
    must(1<count<=65536,'fixture must produce multiple bounded pieces')
    files=['Count','skipped','skipped.paths','uncompiled','stubs','target.log','proof.log','items','Layout','statics']
    files+=['Piece'+str(i) for i in range(count)]
    must({p.name for p in work.glob('Piece*') if re.fullmatch('Piece[0-9]+',p.name)}==set(files[10:]),'piece membership')
    d=out/'complete';d.mkdir()
    copies={}
    for name in files:
        p=work/name
        # Use original raw files, not a normalized or regenerated representation.
        must(p.is_file() and not p.is_symlink(),'missing completed output: '+name)
        shutil.copyfile(p,d/name)
        copies[name]=sha(d/name)
    shutil.copyfile(binary,d/'program')
    copies['program']=sha(d/'program')
    save_json(out/'complete-hashes.json',copies)
    return count,copies

def control(r,original,out):
    inp=bootstrap(r,original);env=env_for(r); work=Path(env['WORK'])
    assembly=r/'bootstrap/assemble.sh'; s=assembly.read_text(); first=sha(assembly)
    must(s.count(PIECE_LOOP)==1,'upstream piece-loop anchor changed')
    # Sole instrumentation change: observe the completed prefix right before the original piece loop.
    patched=s.replace(PIECE_LOOP,'python3 "$SNAPSHOT_DRIVER" snapshot "$PWD" "$SNAPSHOT_OUTPUT"\n'+PIECE_LOOP)
    observer=out/'observer-only-assemble.sh';observer.write_text(patched)
    must(patched.replace('python3 "$SNAPSHOT_DRIVER" snapshot "$PWD" "$SNAPSHOT_OUTPUT"\n','')==s,'observer instrumentation grew')
    env.update(SNAPSHOT_DRIVER=str(Path(__file__).resolve()),SNAPSHOT_OUTPUT=str(out))
    assembly.write_text(patched)
    try:
        run(['timeout','--kill-after=30s','95m','bash','reference/stage0/stage0.sh','--unproved',str(inp/'crates'),str(r/'build/reference-fixture-program')],r,env,out/'control.log')
    finally:
        assembly.write_text(s)
    must(sha(assembly)==first,'pinned assembler was not restored')
    count,copies=complete(r,work,r/'build/reference-fixture-program',out)
    # Reconcile the immutable input graph used by both jobs.
    save_json(out/'mounts.json',mounts(r))
    save_json(out/'control.json',{"source":BASE,"fixture":FIXTURE,"fixture_sha":sha(inp/'main.rt'),"crate_manifest_sha":sha(inp/'crates'),"source_root":str(r),
        "assembly_sha":first,"stage0_sha":sha(r/'reference/stage0/stage0.sh'),"modules_sha":sha(r/'bootstrap/modules.sh'),
        "opts":{k:env[k] for k in CORE_OPTS},"count":count,"snapshot_sha":sha(out/'work.tar.gz'),"manifest_sha":sha(out/'manifest.json'),"complete":copies,
        "checkpoint_verdict":"control_complete","compiler_satisfies_claim":"NOT_TESTED"})
    shutil.copyfile(inp/'main.rt',out/'fixture.rt');shutil.copyfile(inp/'crates',out/'crates')
    print(f'control count={count} executable_sha={copies["program"]}',flush=True)

def resume(r,original,checkpoint,out):
    inp=bootstrap(r,original);env=env_for(r);work=Path(env['WORK'])
    receipt=json.loads((checkpoint/'control.json').read_text())
    must(receipt['source']==BASE and receipt['source_root']==str(r),'source root/provenance differs across jobs')
    for f,k in [(inp/'main.rt','fixture_sha'),(inp/'crates','crate_manifest_sha'),(r/'bootstrap/assemble.sh','assembly_sha'),(r/'reference/stage0/stage0.sh','stage0_sha'),(r/'bootstrap/modules.sh','modules_sha')]:
        must(sha(f)==receipt[k],'exact input differs: '+str(f))
    must(receipt['opts']=={k:env[k] for k in CORE_OPTS},'original evaluator/options differ')
    must(mounts(r)==json.loads((checkpoint/'mounts.json').read_text()),'pinned/generated import mount graph changed')
    must(sha(checkpoint/'work.tar.gz')==receipt['snapshot_sha'] and sha(checkpoint/'manifest.json')==receipt['manifest_sha'],'snapshot integrity')
    unpack(checkpoint,work)
    s=(r/'bootstrap/assemble.sh').read_text()
    stage0=(r/'reference/stage0/stage0.sh').read_text()
    must(s.count(PIECE_LOOP)==1 and s.count(CHECKER_MARK)==1 and stage0.count(FINAL_CHECK_MARK)==1 and s.count(JOIN_MARK)==1,'pinned script boundaries')
    piece_part=s[s.index('piece() {'):s.index(CHECKER_MARK)]
    target_line=[l for l in s.splitlines() if l.startswith('"$ANTT" check ') and ' src/Target.antt ' in l]
    proof_line=[l for l in s.splitlines() if l.startswith('"$ANTT" check ') and ' src/Compiled.antt ' in l]
    must(len(target_line)==len(proof_line)==1,'exact original proof commands')
    preamble='set -euo pipefail\nshopt -s inherit_errexit\nhere="$1/bootstrap"\nexport imports="$here/imports"\nsource "$here/modules.sh"\noutput="$PWD/made"\n'
    # Commands are extracted verbatim from pinned assembly, with only scheduling split.
    gate=out/'recheck-proof-and-count.sh'
    count_part=s[s.index(CHECKER_MARK):s.index(PIECE_LOOP)]
    gate.write_text(preamble+'\n'.join(target_line+proof_line)+'\nrm -f Count\n'+count_part)
    run(['timeout','--kill-after=15s','25m','bash',str(gate),str(r)],work,env,out/'recheck.log')
    count=int((work/'Count').read_text().strip())
    must(count==receipt['count']>1 and sha(work/'Count')==receipt['complete']['Count'],'count recomputed differs')
    middle=count//2
    pieces=out/'partition.sh'
    pieces.write_text(preamble+piece_part+'\nseq "$2" "$3" | each piece\n')
    run(['timeout','--kill-after=15s','35m','bash',str(pieces),str(r),'0',str(middle-1)],work,env,out/'partition-a.log')
    first={str(i):sha(work/('Piece'+str(i))) for i in range(middle)}
    must(all(v==receipt['complete']['Piece'+k] for k,v in first.items()),'first half differs')
    save_json(out/'after-first-pass.json',first)
    # A second process gets the same full persisted state, after independently rechecking the first half.
    must(json.loads((out/'after-first-pass.json').read_text())=={str(i):sha(work/('Piece'+str(i))) for i in range(middle)},'checkpoint changed before second partition')
    run(['timeout','--kill-after=15s','35m','bash',str(pieces),str(r),str(middle),str(count-1)],work,env,out/'partition-b.log')
    join=out/'upstream-join.sh';join.write_text(preamble+s[s.index(JOIN_MARK):])
    run(['timeout','--kill-after=15s','5m','bash',str(join),str(r)],work,env,out/'join.log')
    end=out/'upstream-final-gates.sh'
    end.write_text('set -euo pipefail\nshopt -s inherit_errexit\nhere="$1/reference/stage0"\nexport imports="$here/imports"\nsource "$here/../../bootstrap/modules.sh"\noutput="$1/build/reference-fixture-program"\n'+stage0[stage0.index(FINAL_CHECK_MARK):])
    run(['timeout','--kill-after=15s','10m','bash',str(end),str(r)],work,env,out/'final-gates.log')
    count2,copies=complete(r,work,r/'build/reference-fixture-program',out)
    must(count2==count,'piece count mismatch')
    # Log text can differ due to timing/cache paths; preserve but compare semantic outputs by exact bytes.
    cmp_keys=set(copies)-{'target.log','proof.log'}
    must(cmp_keys==set(receipt['complete'])-{'target.log','proof.log'},'completion membership differs')
    bad={k:[copies[k],receipt['complete'][k]] for k in sorted(cmp_keys) if copies[k]!=receipt['complete'][k]}
    save_json(out/'comparison.json',{"control":receipt["complete"],"resumed":copies,"bad":bad,
        "pieces":count,"first_partition":middle,"second_partition":count-middle,"full_byte_comparison":not bad,
        "original_inputs":BASE,"fixture":FIXTURE,"original_flags_unchanged":True,
        "restored_cross_runner":True,"target_and_compiled_rechecked":True,"original_allowlists_checked":True,
        "executable_invoked":False,"full_compiler_proof":False})
    must(not bad,'resumed semantic outputs differ')
    print(json.dumps({"result":"exact-resumed-piece-and-executable-match","pieces":count,"executable_sha":copies['program'],"full_compiler_proof":False}),flush=True)

if __name__=='__main__':
    mode=sys.argv[1]
    if mode=='snapshot':
        root=Path(sys.argv[2]);out=Path(sys.argv[3]);must(root.name=='reference-fixture-work','unexpected build directory')
        must((root/'Count').is_file() and (root/'src/Whole.antt').is_file(),'incomplete prefix')
        must(not any(re.fullmatch('Piece[0-9]+',n.name) for n in root.glob('Piece*')),'checkpoint not before pieces')
        pack(root,out)
    else:
        p=argparse.ArgumentParser()
        p.add_argument('mode',choices=('control','resume'));p.add_argument('source',type=Path);p.add_argument('original',type=Path);p.add_argument('out',type=Path);p.add_argument('--checkpoint',type=Path)
        a=p.parse_args();a.out.mkdir(exist_ok=False);s=a.source.resolve(strict=True);r=s/'rattle'
        must(subprocess.check_output(['git','rev-parse','HEAD'],cwd=s,text=True).strip()==BASE,'not pinned upstream source')
        run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],s)
        if a.mode=='control': control(r,a.original.resolve(strict=True),a.out.resolve())
        else: resume(r,a.original.resolve(strict=True),a.checkpoint.resolve(strict=True),a.out.resolve())
        run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],s)
