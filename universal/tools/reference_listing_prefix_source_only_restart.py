#!/usr/bin/env python3
"""Test exact retained ordinary listing-prefix source checkpoint restart, stopping before assembly."""
import json
import subprocess
import sys
import zipfile
from pathlib import Path

from reference_fixture_checkpoint import BASE, CAP_CONTENT, bootstrap, env_for, must, path_manifest, run, save_json, sha, unpack
from reference_listing_prefix_size import CACHE_CAP, ROOT_FILES, monitored
from reference_listing_prefix_recover import ORIGINAL_RECEIPT_SHA, MANIFEST_SHA, PRE_ASSEMBLY_CALL, extract_exact, observe, sem_key

SUBSET_ZIP_SHA = "c8bee3932d4d1c927c90e50e224f17a03f06e87c6c91c717e8457e095e93233b"
SUBSET_MANIFEST_SHA = "72ba401c81296c1ccbb5fd65d6a7c4f99e104266edc3dc07409b1ea35158cfe5"
SUBSET_GZIP_SHA = "9cb92e9af3b68dc5e356ad79a27d423b28e2d87bfdc5e1b715b786ac91653898"

def main(source, stage0, earlier_receipt, retained_artifact, receipt):
    must(subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()==BASE,'source pin')
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],source)
    must(earlier_receipt.stat().st_size==428393 and sha(earlier_receipt)==ORIGINAL_RECEIPT_SHA,'original durable metadata mismatch')
    with zipfile.ZipFile(earlier_receipt) as z:
        must(z.testzip() is None,'original metadata CRC')
        stats=json.loads(z.read('prefix-sizing.json'))
        original_inputs=json.loads(z.read('source-inputs.json'))
        original_manifest=z.read('full-work/manifest.json')
        original_subset=z.read('pre-assembly-retained/manifest.json')
        must(z.read('post-mir-pre-assembly-manifest.json')==original_manifest,'cold metadata disagreement')
        original_crates=z.read('crates')
        fixture=z.read('fixture.rt')
        verdict=json.loads(z.read('verdict.json'))
        must(verdict['actual_pinned_listing_prefix_measured'] and not verdict['production_assembly_invoked'] and not verdict['full_listing_started'],'cold receipt scope')
    tmp=receipt.parent/'prior-exact-source-only'
    tmp.mkdir()
    extract_exact(retained_artifact,tmp,SUBSET_ZIP_SHA,15809786)
    must(sha(tmp/'work.tar.gz')==SUBSET_GZIP_SHA==stats['source_only_gzip_sha'],'retained gzip integrity')
    must(sha(tmp/'manifest.json')==SUBSET_MANIFEST_SHA==stats['source_only_manifest_sha'],'retained manifest integrity')
    must((tmp/'manifest.json').read_bytes()==original_subset,'retained manifest differs from cold receipt')
    import hashlib
    must(hashlib.sha256(original_manifest).hexdigest()==MANIFEST_SHA==stats['whole_manifest_sha'],'cold manifest integrity')
    original=json.loads(original_manifest)
    subset=json.loads(original_subset)
    must(len(original)==3056 and sum(v.get('size',0) for v in original.values())==436136696,'cold whole bounds')
    must(len(subset)==1299 and sum(v.get('size',0) for v in subset.values())==172639518,'retained bounds')
    must(subset=={k:v for k,v in original.items() if k=='src' or k.startswith('src/') or k in ROOT_FILES},'retained set differs from cold subset')
    r=source/'rattle'
    inp=bootstrap(r,stage0)
    env=env_for(r)
    work=Path(env['WORK'])
    cache=Path(env['ANTT_CACHE_DIR'])
    must(not work.exists() and not cache.exists(),'not a fresh runner output/cache')
    must((inp/'main.rt').read_bytes()==fixture and sha(inp/'main.rt')==original_inputs['fixture_sha256'],'same fixture')
    chosen=original_inputs['listing_prefix_rows']
    must(tuple(row['name'] for row in chosen)==('core','os','access'),'wrong dependency prefix')
    for row in chosen:
        must(sha(r/row['path'])==row['root_sha256'],'same pinned crate root')
    for p,h in original_inputs['all_exact_rt'].items():
        must(sha(r/p)==h,'same pinned source input '+p)
    wanted='\n'.join(' '.join([row['name'],str(r/row['path']),*row['deps']]) for row in chosen)+'\n'+f'fixture {inp}/main.rt core\n'
    must(wanted.encode()==original_crates,'same absolute source manifest')
    (inp/'crates').write_bytes(original_crates)
    must(sha(inp/'crates')==original_inputs['crate_manifest_sha256'],'same dependency manifest')
    actual=unpack(tmp,work)
    must(actual==subset and not cache.exists(),'retained-only restore differs')
    must(all(not (work/k).exists() for k in set(original)-set(subset)),'unexpected cold-only file present')
    save_json(receipt/'initial-retained-manifest.json',actual)
    save_json(receipt/'inputs.json',{'pinned_source':BASE,'argc_flags':['--unproved'],
        'cold_manifest_sha':MANIFEST_SHA,'retained_manifest_sha':SUBSET_MANIFEST_SHA,
        'retained_zip_sha':SUBSET_ZIP_SHA,'retained_gzip_sha':SUBSET_GZIP_SHA,
        'retained_paths':len(actual),'retained_raw_bytes':172639518,
        'source_and_dependency_manifest_identical':True,'initial_cache_absent':True,
        'whole_checkpoint_materialized':False,'only_retained_checkpoint_restored':True,
        'opts':{key:env[key] for key in ('JOBS','JOB_MEMORY','ANTT','ANTT_CACHE_DIR','SKIPPED','UNCOMPILED','WORK')}})
    upstream=r/'reference/stage0/stage0.sh'
    original_script=upstream.read_text()
    script_hash=sha(upstream)
    must(original_script.count(PRE_ASSEMBLY_CALL)==1,'original pre-assembly call mismatch')
    replacement='python3 "$RECOVERY_SCRIPT" observe "$PWD" "$RECOVERY_RECEIPT"\nexit 0\n'
    instrumented=original_script.replace(PRE_ASSEMBLY_CALL,replacement)
    must(instrumented.replace(replacement,PRE_ASSEMBLY_CALL)==original_script,'unexpected script changes')
    (receipt/'observed-retained-start-stage0.sh').write_text(instrumented)
    env.update(RECOVERY_SCRIPT=str(Path(__file__).resolve()),RECOVERY_RECEIPT=str(receipt))
    upstream.write_text(instrumented)
    try:
        monitored(['bash','reference/stage0/stage0.sh','--unproved',str(inp/'crates'),str(r/'build/reference-fixture-program')],r,env,work,cache,receipt)
    finally:
        upstream.write_text(original_script)
    must(sha(upstream)==script_hash,'source modification not restored')
    must(not (r/'build/reference-fixture-program').exists(),'unexpected executable')
    resumed=json.loads((receipt/'resumed-work-manifest.json').read_text())
    termination=json.loads((receipt/'termination.json').read_text())
    must(termination['work_apparent_bytes']<=CAP_CONTENT and termination['cache_apparent_bytes']<=CACHE_CAP,'final measurement exceeds bound')
    initial_sem={k:v for k,v in original.items() if sem_key(k,v)}
    resumed_sem={k:v for k,v in resumed.items() if sem_key(k,v)}
    must(len(initial_sem)==2409,'cold semantic path count')
    added=sorted(set(resumed_sem)-set(initial_sem))
    absent=sorted(set(initial_sem)-set(resumed_sem))
    diffs={k:{'cold':initial_sem[k],'retained_restart':resumed_sem[k]} for k in sorted(set(initial_sem)&set(resumed_sem)) if initial_sem[k]!=resumed_sem[k]}
    report={'source':BASE,'retained_only_initial_paths':1299,'retained_only_initial_raw_bytes':172639518,
        'cold_semantic_paths':len(initial_sem),'resumed_semantic_paths':len(resumed_sem),
        'semantic_added':added,'semantic_missing':absent,'semantic_mismatch':diffs,
        'all_semantic_bytes_exact':not (added or absent or diffs),
        'whole_path_delta_names':sorted(k for k in set(original)|set(resumed) if original.get(k)!=resumed.get(k)),
        'original_raw_semantic_records_restored':sum(k not in subset and resumed.get(k)==v for k,v in initial_sem.items()),
        'whole_checkpoint_materialized':False,'assembly_invoked':False,'target_execution':False,
        'full_listing_fit':'UNMEASURED','full_compiler_proof':False}
    save_json(receipt/'retained-restart-comparison.json',report)
    must(report['all_semantic_bytes_exact'],'retained-only restart changed actual frontend outputs')
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],source)
    print(json.dumps({k:v for k,v in report.items() if k not in ('whole_path_delta_names','semantic_mismatch')},sort_keys=True),flush=True)

if __name__=='__main__':
    if sys.argv[1]=='observe':
        observe(Path(sys.argv[2]),Path(sys.argv[3]))
    else:
        paths=[Path(p).resolve() for p in sys.argv[1:]]
        receipt=paths[-1]
        receipt.mkdir(exist_ok=False)
        try:
            main(*paths)
        except Exception as e:
            save_json(receipt/'stop.json',{'status':'NOT_VERIFIED','failure_type':type(e).__name__,'reason':str(e),
                'full_listing_fit':'UNMEASURED','full_compiler_proof':False})
            raise
