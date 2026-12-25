#!/usr/bin/env python3
"""Capture an actual completed-names/pre-MIR WORK and resume it on a separate runner."""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

from reference_fixture_checkpoint import BASE, CAP_CONTENT, CAP_COMPRESSED, bootstrap, env_for, must, path_manifest, pack, run, save_json, sha, unpack
from reference_listing_prefix_size import CACHE_CAP, monitored
from reference_listing_prefix_recover import ORIGINAL_RECEIPT_SHA, MANIFEST_SHA, PRE_ASSEMBLY_CALL, observe, sem_key

NAMES_ANCHOR = '# MIR, in batches of items.\n'
EXPECTED_PREFIX = ('core','os','access')
EARLY_FIELDS = ('JOBS','JOB_MEMORY','ANTT','ANTT_CACHE_DIR','SKIPPED','UNCOMPILED','WORK')

def cold_metadata(prior):
    must(prior.stat().st_size==428393 and sha(prior)==ORIGINAL_RECEIPT_SHA,'wrong original durable receipt')
    with zipfile.ZipFile(prior) as z:
        must(z.testzip() is None,'original receipt CRC')
        final_raw=z.read('full-work/manifest.json')
        must(z.read('post-mir-pre-assembly-manifest.json')==final_raw and hashlib.sha256(final_raw).hexdigest()==MANIFEST_SHA,'cold final manifest mismatch')
        early_raw=z.read('after-names-manifest.json')
        early=json.loads(early_raw)
        final=json.loads(final_raw)
        must(len(early)==843 and sum(v.get('size',0) for v in early.values())==363079757,'cold names phase shape')
        must(len(final)==3056 and sum(v.get('size',0) for v in final.values())==436136696,'cold final phase shape')
        must(sum(sem_key(k,v) for k,v in final.items())==2409,'cold final semantic count')
        summary=json.loads(z.read('after-names.json'))
        must(summary['mir_modules']==0 and summary['named_modules']==4 and not summary['assembly_invoked'],'cold early boundary')
        verdict=json.loads(z.read('verdict.json'))
        must(verdict['actual_pinned_listing_prefix_measured'] and not verdict['production_assembly_invoked'] and not verdict['full_listing_started'],'original comparator scope')
        return early,final,hashlib.sha256(early_raw).hexdigest(),json.loads(z.read('source-inputs.json')),z.read('fixture.rt'),z.read('crates')

def prepare(source,stage0,cold):
    must(subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()==BASE,'source pin')
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],source)
    _,_,early_hash,source_inputs,fixture,crates=cold
    r=source/'rattle'
    inp=bootstrap(r,stage0)
    env=env_for(r)
    work=Path(env['WORK']);cache=Path(env['ANTT_CACHE_DIR'])
    must(not work.exists() and not cache.exists(),'not fresh output/cache')
    must((inp/'main.rt').read_bytes()==fixture and sha(inp/'main.rt')==source_inputs['fixture_sha256'],'same fixture')
    chosen=source_inputs['listing_prefix_rows']
    must(tuple(row['name'] for row in chosen)==EXPECTED_PREFIX,'wrong prefix')
    for row in chosen:
        must(sha(r/row['path'])==row['root_sha256'],'same exact crate root')
    for p,h in source_inputs['all_exact_rt'].items():
        must(sha(r/p)==h,'same exact input '+p)
    expected='\n'.join(' '.join([row['name'],str(r/row['path']),*row['deps']]) for row in chosen)+'\n'+f'fixture {inp}/main.rt core\n'
    must(expected.encode()==crates,'dependency manifest or checkout location differs')
    (inp/'crates').write_bytes(crates)
    must(sha(inp/'crates')==source_inputs['crate_manifest_sha256'],'same manifest digest')
    identity={'source':BASE,'fixture_sha':sha(inp/'main.rt'),'dependencies_sha':sha(inp/'crates'),
        'stage0_sha':sha(r/'reference/stage0/stage0.sh'),'modules_sha':sha(r/'bootstrap/modules.sh'),
        'cold_early_manifest_sha':early_hash,'cold_final_manifest_sha':MANIFEST_SHA,
        'original_flags':['--unproved'],'opts':{k:env[k] for k in EARLY_FIELDS}}
    return r,inp,env,work,cache,identity

def assert_names_only(work,manifest):
    for name in ('antt-project.json','src/Every.antt','src/Crate_core.antt','src/Crate_os.antt','src/Crate_access.antt','src/Crate_fixture.antt'):
        must(name in manifest,'missing names checkpoint module '+name)
    must(sum(k.startswith('src/Crate_') and k.endswith('.antt') for k in manifest)==4,'wrong names count')
    must(not any(k.startswith('src/Mir') or re.match(r'^Mir[0-9]+',k) for k in manifest),'MIR already generated')
    must(not any(x in manifest for x in ('Ends','Main','Count','statics','src/Whole.antt')) and not any(work.glob('Piece*')),'unexpected later phase')

def compare(before,after):
    a={k:v for k,v in before.items() if sem_key(k,v)}
    b={k:v for k,v in after.items() if sem_key(k,v)}
    added=sorted(set(b)-set(a))
    absent=sorted(set(a)-set(b))
    diffs={k:{'cold':a[k],'actual':b[k]} for k in sorted(set(a)&set(b)) if a[k]!=b[k]}
    return {'semantic_before':len(a),'semantic_after':len(b),'semantic_added':added,'semantic_missing':absent,
        'semantic_mismatch':diffs,'all_semantic_bytes_exact':not (added or absent or diffs),
        'whole_path_delta_names':sorted(k for k in set(before)|set(after) if before.get(k)!=after.get(k))}

def snapshot_phase(work,snapshot,receipt):
    must(work.name=='reference-fixture-work','unexpected WORK')
    actual,raw=path_manifest(work)
    assert_names_only(work,actual)
    must(pack(work,snapshot)==actual,'actual snapshot changed while archiving')
    record={'actual_completed_names':True,'actual_pre_mir':True,'mir_modules':0,'named_modules':4,'actual_paths':len(actual),
       'work_raw_bytes':raw,'archive_bytes':(snapshot/'work.tar.gz').stat().st_size,'archive_sha':sha(snapshot/'work.tar.gz'),
       'manifest_sha':sha(snapshot/'manifest.json'),'assembly_invoked':False,'target_execution':False,'full_compiler_proof':False}
    save_json(receipt/'captured-boundary.json',record)
    save_json(receipt/'captured-work-manifest.json',actual)
    print(json.dumps(record,sort_keys=True),flush=True)

def check_final_bounds(receipt):
    term=json.loads((receipt/'termination.json').read_text())
    must(term['work_apparent_bytes']<=CAP_CONTENT and term['cache_apparent_bytes']<=CACHE_CAP,'final measured resource cap')
    return term

def capture(source,stage0,prior,receipt,snapshot):
    cold=cold_metadata(prior)
    r,inp,env,work,cache,identity=prepare(source,stage0,cold)
    save_json(receipt/'capture-inputs.json',identity)
    snapshot.mkdir(exist_ok=False)
    upstream=r/'reference/stage0/stage0.sh'
    original=upstream.read_text()
    must(original.count(NAMES_ANCHOR)==1 and original.count(PRE_ASSEMBLY_CALL)==1,'original phase anchors changed')
    observe_line='python3 "$PHASE_DRIVER" snapshot "$PWD" "$PHASE_SNAPSHOT" "$PHASE_RECEIPT"\nexit 0\n'
    unreachable_assembly='echo "unexpected assembly boundary during names-only capture" >&2\nexit 97\n'
    inst=original.replace(NAMES_ANCHOR,observe_line).replace(PRE_ASSEMBLY_CALL,unreachable_assembly)
    must(inst.replace(observe_line,NAMES_ANCHOR).replace(unreachable_assembly,PRE_ASSEMBLY_CALL)==original,'unexpected upstream modification')
    (receipt/'observed-capture-stage0.sh').write_text(inst)
    env.update(PHASE_DRIVER=str(Path(__file__).resolve()),PHASE_RECEIPT=str(receipt),PHASE_SNAPSHOT=str(snapshot))
    upstream.write_text(inst)
    try:
        monitored(['bash','reference/stage0/stage0.sh','--unproved',str(inp/'crates'),str(r/'build/reference-fixture-program')],r,env,work,cache,receipt)
    finally:
        upstream.write_text(original)
    must(sha(upstream)==identity['stage0_sha'] and not (r/'build/reference-fixture-program').exists(),'unexpected source or executable')
    term=check_final_bounds(receipt)
    saved=json.loads((snapshot/'manifest.json').read_text())
    must(saved==path_manifest(work)[0],'checkpoint differs after genuinely stopping upstream')
    assert_names_only(work,saved)
    report=compare(cold[0],saved)
    save_json(receipt/'capture-comparison.json',report)
    must(report['all_semantic_bytes_exact'],'capture semantic names phase differs from original')
    summary=json.loads((receipt/'captured-boundary.json').read_text())
    info={'identity':identity,'actual_boundary':summary,'capture_exit':term,'exact_cold_names_semantic_match':True}
    save_json(snapshot/'snapshot.json',info)
    save_json(receipt/'snapshot.json',info)
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],source)

def extract_snapshot(zpath,dest,expected_zip_sha):
    must(re.fullmatch(r'[0-9a-f]{64}',expected_zip_sha) is not None,'expected snapshot ZIP digest missing')
    must(sha(zpath)==expected_zip_sha and zpath.stat().st_size<=CAP_COMPRESSED+4*1024**2,'snapshot ZIP digest/size mismatch')
    dest.mkdir()
    with zipfile.ZipFile(zpath) as z:
        must(set(z.namelist())=={'work.tar.gz','manifest.json','snapshot.json'} and len(z.namelist())==3,'snapshot ZIP member set')
        for row in z.infolist():
            limit=CAP_COMPRESSED if row.filename=='work.tar.gz' else 4*1024**2
            must(row.file_size<=limit,'snapshot member exceeds transfer bound')
            with z.open(row) as f,(dest/row.filename).open('xb') as o:shutil.copyfileobj(f,o,1024*1024)

def resume(source,stage0,prior,receipt,zpath):
    cold=cold_metadata(prior)
    r,inp,env,work,cache,identity=prepare(source,stage0,cold)
    restore=receipt.parent/'actual-premir-capture'
    expected=os.environ['CAPTURE_DIGEST'].removeprefix('sha256:')
    extract_snapshot(zpath,restore,expected)
    info=json.loads((restore/'snapshot.json').read_text())
    must(info['identity']==identity,'cross-runner source/options/manifest identity differs')
    boundary=info['actual_boundary']
    must(boundary['actual_completed_names'] and boundary['actual_pre_mir'] and boundary['mir_modules']==0 and not boundary['assembly_invoked'],'capture did not genuinely stop before MIR')
    must(info['capture_exit']['exit']==0 and info['capture_exit']['bounded_stop_reason'] is None and info['exact_cold_names_semantic_match'],'capture failed')
    must(sha(restore/'work.tar.gz')==boundary['archive_sha'] and sha(restore/'manifest.json')==boundary['manifest_sha'],'actual checkpoint inner hashes')
    recovered=unpack(restore,work)
    assert_names_only(work,recovered)
    must(len(recovered)==boundary['actual_paths'] and sum(v.get('size',0) for v in recovered.values())==boundary['work_raw_bytes'],'actual restored snapshot sizing')
    restore_report=compare(cold[0],recovered)
    save_json(receipt/'restored-names-comparison.json',restore_report)
    must(restore_report['all_semantic_bytes_exact'] and not cache.exists(),'restored original completed names differs or cache present')
    save_json(receipt/'resume-inputs.json',{'identity':identity,'actual_capture_zip_sha':expected,
        'actual_capture_zip_bytes':zpath.stat().st_size,'capture':info,'fresh_cache_absent':True,'restored_full_checkpoint_exact':True})
    upstream=r/'reference/stage0/stage0.sh'
    original=upstream.read_text()
    must(original.count(PRE_ASSEMBLY_CALL)==1,'original pre-assembly call changed')
    observe_line='python3 "$RECOVERY_SCRIPT" observe "$PWD" "$RECOVERY_RECEIPT"\nexit 0\n'
    inst=original.replace(PRE_ASSEMBLY_CALL,observe_line)
    must(inst.replace(observe_line,PRE_ASSEMBLY_CALL)==original,'unexpected upstream modification')
    (receipt/'observed-resume-stage0.sh').write_text(inst)
    env.update(RECOVERY_SCRIPT=str(Path(__file__).resolve()),RECOVERY_RECEIPT=str(receipt))
    upstream.write_text(inst)
    try:
        monitored(['bash','reference/stage0/stage0.sh','--unproved',str(inp/'crates'),str(r/'build/reference-fixture-program')],r,env,work,cache,receipt)
    finally:
        upstream.write_text(original)
    must(sha(upstream)==identity['stage0_sha'] and not (r/'build/reference-fixture-program').exists(),'unexpected source or executable')
    check_final_bounds(receipt)
    final=json.loads((receipt/'resumed-work-manifest.json').read_text())
    report=compare(cold[1],final)
    report.update({'actual_separate_capture_restored':True,'actual_premir_capture':True,'original_captured_paths':len(recovered),
        'new_semantic_records':sum(k not in recovered for k,v in final.items() if sem_key(k,v)),
        'assembly_invoked':False,'target_execution':False,'full_listing_fit':'UNMEASURED','full_compiler_proof':False})
    save_json(receipt/'resume-comparison.json',report)
    must(report['all_semantic_bytes_exact'],'resumed final semantic outputs differ')
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],source)
    print(json.dumps({k:v for k,v in report.items() if k not in ('semantic_mismatch','whole_path_delta_names')},sort_keys=True),flush=True)

if __name__=='__main__':
    mode=sys.argv[1]
    paths=[Path(x).resolve() for x in sys.argv[2:]]
    if mode=='snapshot':
        snapshot_phase(*paths)
    elif mode=='observe':
        observe(*paths)
    elif mode in ('capture','resume'):
        receipt=paths[3]
        receipt.mkdir(exist_ok=False)
        try:
            (capture if mode=='capture' else resume)(*paths)
        except Exception as e:
            save_json(receipt/'stop.json',{'status':'NOT_VERIFIED','failure_type':type(e).__name__,'reason':str(e),'full_compiler_proof':False})
            raise
    else:raise ValueError('unexpected mode')
