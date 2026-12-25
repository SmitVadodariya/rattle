#!/usr/bin/env python3
"""Bounded real reference-frontend sizing on first 3 listing dependency crates, not the full listing."""
import hashlib,json,os,shutil,signal,subprocess,sys,time,zipfile
from pathlib import Path
from reference_fixture_checkpoint import BASE, FIXTURE, CAP_CONTENT, CAP_COMPRESSED, bootstrap, env_for, must, sha, save_json, path_manifest, pack, run

PREDECESSOR_SHA="121e0dccfbbbc7d66987f3f5efcafbad9da177fb0bca681bf5e7a09236e5d61e"
STOP_LABEL="post-mir-pre-assembly"
RUN_LIMIT=3600
MIN_FREE=8*1024**3
CACHE_CAP=4*1024**3
FIRST_THREE=('core','os','access')
ROOT_FILES={'antt-project.json','statics','skipped','Main','Ends'}

def bytes_on_disk(p):
    if not p.exists():return 0
    for _ in range(3):
        result=subprocess.run(['du','-sb','--',str(p)],text=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        if result.returncode==0 and result.stdout.strip():return int(result.stdout.split()[0])
        time.sleep(0.2)
    raise RuntimeError('could not measure bounded workspace: '+str(p))

def phase(label,work,receipt):
    manifest,n=path_manifest(work)
    record={"label":label,"paths":len(manifest),"regular_files":sum(r['type']=='file' for r in manifest.values()),
            "raw_file_bytes":n,"src_bytes":sum(r.get('size',0) for k,r in manifest.items() if k.startswith('src/')),
            "named_modules":sum(k.startswith('src/Crate_') and k.endswith('.antt') for k in manifest),
            "mir_modules":sum(k.startswith('src/Mir') and k.endswith('.antt') for k in manifest),
            "assembly_invoked":False,"full_listing":False}
    save_json(receipt/(label+'.json'),record)
    save_json(receipt/(label+'-manifest.json'),manifest)
    print(json.dumps(record,sort_keys=True),flush=True)
    if label!=STOP_LABEL: return
    # Stage0 has generated Whole/MIR and statics but has not invoked assemble.sh.
    must(ROOT_FILES.issubset(manifest) and 'src/Whole.antt' in manifest,'no complete original pre-assembler inputs')
    must(not (work/'Count').exists() and not any(work.glob('Piece*')),'assembler unexpectedly ran')
    # Preserve the actual whole same-WORK checkpoint; no synthetic fill or extrapolation.
    full=receipt/'full-work';full.mkdir()
    saved=pack(work,full)
    must(saved==manifest,'original complete stage checkpoint changed')
    # Also measure a derived pre-assembly source-only subset. Unlike the prior
    # post-layout fixture comparator, this subset is not certified sufficient
    # to restart the frontend; keep that distinction in the receipt.
    retained={k:v for k,v in manifest.items() if k=='src' or k.startswith('src/') or k in ROOT_FILES}
    small=receipt/'pre-assembly-retained';small.mkdir()
    dir_tmp=receipt.parent/'retained-prefix';dir_tmp.mkdir()
    for name,row in retained.items():
        p=dir_tmp/name
        if row['type']=='dir':p.mkdir();p.chmod(row['mode'])
        else:shutil.copy2(work/name,p)
    check,m=path_manifest(dir_tmp)
    must(check==retained,'derived input bytes differ')
    must(pack(dir_tmp,small)==retained,'derived archive mismatch')
    save_json(receipt/'prefix-sizing.json',{"actual_first_three_listing_crates":FIRST_THREE,
        "original_raw_bytes":n,"whole_paths":len(manifest),"whole_gzip_bytes":(full/'work.tar.gz').stat().st_size,
        "whole_gzip_sha":sha(full/'work.tar.gz'),"whole_manifest_sha":sha(full/'manifest.json'),
        "source_only_raw_bytes":m,"source_only_paths":len(retained),"source_only_gzip_bytes":(small/'work.tar.gz').stat().st_size,
        "source_only_gzip_sha":sha(small/'work.tar.gz'),"source_only_manifest_sha":sha(small/'manifest.json'),
        "source_only_restart_sufficiency":"UNTESTED","source":BASE,"full_listing_fit":"UNMEASURED","target_execution":False,
        "assembler_invoked":False,"full_compiler_proof":False})
    print(json.dumps(json.loads((receipt/'prefix-sizing.json').read_text()),sort_keys=True),flush=True)

def monitored(cmd,cwd,env,work,cache,receipt):
    began=time.monotonic();reason=None
    with (receipt/'stage0-prefix.log').open('xb') as log,(receipt/'samples.tsv').open('w') as samples:
        samples.write('elapsed_s\twork_apparent_bytes\tcache_apparent_bytes\tavailable_disk_bytes\n');samples.flush()
        with subprocess.Popen(cmd,cwd=cwd,env=env,stdout=log,stderr=subprocess.STDOUT,start_new_session=True) as proc:
            i=0
            try:
                while proc.poll() is None:
                    elapsed=time.monotonic()-began
                    wb=bytes_on_disk(work); cb=bytes_on_disk(cache); avail=shutil.disk_usage(cwd).free
                    samples.write(f'{elapsed:.2f}\t{wb}\t{cb}\t{avail}\n');samples.flush()
                    if i%12==0:print(f'prefix heartbeat secs={elapsed:.1f} work={wb} cache={cb} free={avail}',flush=True)
                    i+=1
                    if elapsed>RUN_LIMIT:reason='one-hour pre-assembly budget'
                    elif wb>CAP_CONTENT:reason='768 MiB whole-work budget'
                    elif cb>CACHE_CAP:reason='4 GiB cache budget'
                    elif avail<MIN_FREE:reason='8 GiB disk reserve'
                    if reason:break
                    time.sleep(5)
            except Exception as error:
                reason='measurement failed: '+str(error)
            finally:
                if proc.poll() is None:
                    try:os.killpg(proc.pid,signal.SIGTERM)
                    except ProcessLookupError:pass
                    try:proc.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        try:os.killpg(proc.pid,signal.SIGKILL)
                        except ProcessLookupError:pass
                        proc.wait()
            status=proc.wait()
    save_json(receipt/'termination.json',{"exit":status,"bounded_stop_reason":reason,"elapsed_s":time.monotonic()-began,
        "work_apparent_bytes":bytes_on_disk(work),"cache_apparent_bytes":bytes_on_disk(cache)})
    if status or reason:
        print((receipt/'stage0-prefix.log').read_text(errors='replace')[-6000:],flush=True)
    must(status==0 and not reason,'bounded prefix did not reach actual checkpoint')

def main():
    source,stage0,prior,receipt=map(lambda p:Path(p).resolve(),sys.argv[1:])
    receipt.mkdir(exist_ok=False)
    must(subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()==BASE,'source pin')
    must(sha(prior)==PREDECESSOR_SHA,'wrong independently verified source closure archive')
    with zipfile.ZipFile(prior) as z:
        must(z.testzip() is None,'original closure artifact CRC')
        closures=json.loads(z.read('crate-closures.json'))
        must(len(closures['listing'])==79,'unexpected listing crate count')
        chosen=closures['listing'][:3];must(tuple(x['name'] for x in chosen)==FIRST_THREE,'wrong prefix')
        all_files={}
        for line in z.read('source-files.sha256').decode().splitlines():
            h,p=line.split('  ');all_files[p]=h
    r=source/'rattle';inp=bootstrap(r,stage0)
    # Fixture is only the final main required by the original frontend. Every
    # actual dependency crate in this prefix is copied from the pinned listing order.
    lines=[];seen=set();manifest_hashes={}
    for row in chosen:
        must(all(d in seen for d in row['deps']),'closure ordering')
        seen.add(row['name'])
        path=r/row['path'];must(sha(path)==row['root_sha256'],'pinned crate root changed')
        for f in path.parent.rglob('*.rt'):
            rel=f.relative_to(r).as_posix();must(sha(f)==all_files[rel],'pinned input mismatch '+rel)
            manifest_hashes[rel]=all_files[rel]
        lines.append(' '.join([row['name'],str(path),*row['deps']]))
    lines.append(f'fixture {inp}/main.rt core')
    (inp/'crates').write_text('\n'.join(lines)+'\n')
    save_json(receipt/'source-inputs.json',{"source":BASE,"listing_prefix_rows":chosen,"all_exact_rt":manifest_hashes,
        "fixture_sha256":sha(inp/'main.rt'),"fixture":FIXTURE,"crate_manifest_sha256":sha(inp/'crates')})
    shutil.copyfile(inp/'crates',receipt/'crates');shutil.copyfile(inp/'main.rt',receipt/'fixture.rt')
    env=env_for(r);env.update(SIZE_DRIVER=str(Path(__file__).resolve()),SIZE_RECEIPT=str(receipt))
    w=Path(env['WORK']);cache=Path(env['ANTT_CACHE_DIR'])
    original=r/'reference/stage0/stage0.sh';s=original.read_text();source_hash=sha(original)
    anchors={
       '# Names, a crate at a time.':'after-syntax',
       '# MIR, in batches of items.':'after-names',
       '"$here/../../bootstrap/assemble.sh" made':STOP_LABEL
    }
    result=s
    for anchor,label in anchors.items():
        exact=anchor+'\n';must(result.count(exact)==1,'pinned stage0 boundary changed')
        observe=f'python3 "$SIZE_DRIVER" phase {label} "$PWD" "$SIZE_RECEIPT"\n'
        replacement=observe+'exit 0\n' if label==STOP_LABEL else observe+exact
        result=result.replace(exact,replacement)
    (receipt/'observed-prefix-stage0.sh').write_text(result)
    original.write_text(result)
    try:
        monitored(['bash','reference/stage0/stage0.sh','--unproved',str(inp/'crates'),str(r/'build/reference-fixture-program')],r,env,w,cache,receipt)
    finally:
        original.write_text(s)
    must(sha(original)==source_hash,'original stage0 not restored')
    must((receipt/'prefix-sizing.json').is_file() and not (r/'build/reference-fixture-program').exists(),'pre-assemble result or absent binary not proven')
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],source)
    save_json(receipt/'verdict.json',{"actual_pinned_listing_prefix_measured":True,"production_assembly_invoked":False,
       "target_execution":False,"full_listing_started":False,"full_listing_fit":"UNMEASURED",
       "fixture_main_only_for_frontend":True,"source_only_restart_sufficiency":"UNTESTED","full_compiler_proof":False})

if __name__=='__main__':
    if sys.argv[1]=='phase':phase(sys.argv[2],Path(sys.argv[3]),Path(sys.argv[4]))
    else:main()
