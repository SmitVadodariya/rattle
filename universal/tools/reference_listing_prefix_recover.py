#!/usr/bin/env python3
"""Restore the exact earlier 3-crate same-WORK state, replay one actual missing MIR batch,
and compare original pre-assembly bytes. No codegen or target execution.
"""
import json,os,re,shutil,subprocess,sys,zipfile
from pathlib import Path
from reference_fixture_checkpoint import BASE,FIXTURE,bootstrap,env_for,must,sha,unpack,path_manifest,save_json,run
from reference_listing_prefix_size import monitored,STOP_LABEL,ROOT_FILES

ORIGINAL_RECEIPT_SHA="ce41a4378cea43fbd8e83f62c91724edc7628972486f0cf2e767b84616361b9b"
ORIGINAL_FULL_SHA="e3e4afc70a818ec04348e6e3a553d3a2918d4e866f5e822b6eaa9bd368e0f57c"
WORK_SHA="48d2af940b9705a72aae684909e08e7a9fa15d7b46d84fb98b08fd987bd76cab"
MANIFEST_SHA="53e2d65d3ac0dcddcd5019211b4796efb0746f75b72f7324cf8677c3a03dc57b"
PRE_ASSEMBLY_CALL='"$here/../../bootstrap/assemble.sh" made\n'

def observe(work,receipt):
    must(not (work/'Count').exists() and not any(work.glob('Piece*')),'unexpected assembly')
    actual,raw=path_manifest(work)
    save_json(receipt/'resumed-work-manifest.json',actual)
    save_json(receipt/'resumed-boundary.json',{"actual_paths":len(actual),"raw_file_bytes":raw,
       "pre_assembly":True,"target_execution":False,
       "mir_modules":sum(k.startswith('src/Mir') and k.endswith('.antt') for k in actual),
       "named_modules":sum(k.startswith('src/Crate_') and k.endswith('.antt') for k in actual)})
    print('same-WORK original pre-assembly boundary reached',flush=True)

def extract_exact(p,out,expected,size):
    must(p.stat().st_size==size and sha(p)==expected,'original artifact sha or size')
    with zipfile.ZipFile(p) as z:
        must(z.testzip() is None,'original ZIP CRC')
        names=z.namelist();must(len(names)==len(set(names)) and set(names)=={'work.tar.gz','manifest.json'},'original checkpoint members')
        for n in names:
            with z.open(n) as s,(out/n).open('xb') as f:shutil.copyfileobj(s,f,1024*1024)

def sem_key(name,row):
    # All generated source modules (including the derived Whole, Step modules and
    # project library manifest); original raw evaluations and source-piece records
    # are also checked; only transient log/output/calls files are not claims.
    if name=='src' or name.startswith('src/') or name=='pieces' or name.startswith('pieces/') or name in ROOT_FILES:
        return True
    return row['type']=='file' and bool(re.fullmatch(r'(?:Syntax[0-9]+_[A-Za-z0-9_]+(?:\.list)?|Crate_.+|Part[0-9]+_.+|Imported_.+|Mir[0-9]+|Main|Ends|BuiltIn|Definers)',name)) and not name.endswith(('.log','.out','.new'))

def main():
    source,stage0,earlier_receipt,full_artifact,receipt=map(lambda p:Path(p).resolve(),sys.argv[1:])
    receipt.mkdir(exist_ok=False)
    must(subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()==BASE,'source pin')
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],source)
    must(earlier_receipt.stat().st_size==428393 and sha(earlier_receipt)==ORIGINAL_RECEIPT_SHA,'original durable metadata mismatch')
    with zipfile.ZipFile(earlier_receipt) as z:
        must(z.testzip() is None,'original metadata CRC')
        orig_verdict=json.loads(z.read('verdict.json'))
        orig_stats=json.loads(z.read('prefix-sizing.json'))
        orig_inputs=json.loads(z.read('source-inputs.json'))
        earlier_manifest=z.read('post-mir-pre-assembly-manifest.json')
        earlier_crates=z.read('crates'); fixture=z.read('fixture.rt')
        must(orig_verdict['actual_pinned_listing_prefix_measured'] and not orig_verdict['production_assembly_invoked'] and not orig_verdict['full_listing_started'],'original was not bounded pre-assembly')
    tmp=receipt.parent/'prior-exact-work';tmp.mkdir()
    extract_exact(full_artifact,tmp,ORIGINAL_FULL_SHA,37411439)
    must(sha(tmp/'work.tar.gz')==WORK_SHA==orig_stats['whole_gzip_sha'],'original gzip SHA')
    must(sha(tmp/'manifest.json')==MANIFEST_SHA==orig_stats['whole_manifest_sha'] and (tmp/'manifest.json').read_bytes()==earlier_manifest,'original whole manifest SHA or bytes')
    r=source/'rattle';inp=bootstrap(r,stage0);env=env_for(r);work=Path(env['WORK']);cache=Path(env['ANTT_CACHE_DIR'])
    must((inp/'main.rt').read_bytes()==fixture and sha(inp/'main.rt')==orig_inputs['fixture_sha256'],'same fixture')
    for row in orig_inputs['listing_prefix_rows']:
        must(sha(r/row['path'])==row['root_sha256'],'same pinned listing crate root')
    for p,h in orig_inputs['all_exact_rt'].items():
        must(sha(r/p)==h,'same full source input '+p)
    # The manifest is byte-identical to the completed run and still names the
    # same checkout/fixture location. No changed crate order or dependency set.
    chosen=orig_inputs['listing_prefix_rows']
    wanted='\n'.join(' '.join([x['name'],str(r/x['path']),*x['deps']]) for x in chosen)+'\n'+f'fixture {inp}/main.rt core\n'
    must(wanted.encode()==earlier_crates,'same-WORK absolute source manifest changed')
    (inp/'crates').write_bytes(earlier_crates);must(sha(inp/'crates')==orig_inputs['crate_manifest_sha256'],'same exact dependency manifest digest')
    original=unpack(tmp,work)
    must(len(original)==3056 and sum(x.get('size',0) for x in original.values())==436136696,'original whole work sizing')
    # Emulate an interrupted single translation unit by removing just the actual
    # original raw result and generated source, in a private restored copy.
    # No synthetic bytes substituted; full original snapshot remains immutable.
    candidates=sorted([(row['size'],name) for name,row in original.items() if re.fullmatch('Mir[0-9]+',name) and
        row['type']=='file' and row['size']>8192 and 'src/'+name+'.antt' in original])
    must(bool(candidates),'no nontrivial actual MIR candidate')
    _,name=candidates[len(candidates)//2]
    missing=[name,'src/'+name+'.antt']
    save_json(receipt/'intentional-missing.json',{"actual_original_mir":name,"lost_records":{k:original[k] for k in missing},
        "method":"remove this exact complete raw/derived pair from verified private copy; keep immutable original artifact",
        "candidate_count":len(candidates)})
    for k in missing:
        must((work/k).is_file() and sha(work/k)==original[k]['sha'],'missing candidate hash mismatch')
        (work/k).unlink()
    must(all(not (work/k).exists() for k in missing),'recomputation not required')
    upstream=r/'reference/stage0/stage0.sh';s=upstream.read_text();h=sha(upstream)
    must(s.count(PRE_ASSEMBLY_CALL)==1,'original pre-assembly call mismatch')
    # One observation + explicit stop replaces only assembly invocation.
    replacement='python3 "$RECOVERY_SCRIPT" observe "$PWD" "$RECOVERY_RECEIPT"\nexit 0\n'
    instrumented=s.replace(PRE_ASSEMBLY_CALL,replacement)
    must(instrumented.replace(replacement,PRE_ASSEMBLY_CALL)==s,'unexpected upstream change')
    (receipt/'observed-recovery-stage0.sh').write_text(instrumented)
    env.update(RECOVERY_SCRIPT=str(Path(__file__).resolve()),RECOVERY_RECEIPT=str(receipt))
    upstream.write_text(instrumented)
    try:
        monitored(['bash','reference/stage0/stage0.sh','--unproved',str(inp/'crates'),str(r/'build/reference-fixture-program')],r,env,work,cache,receipt)
    finally:
        upstream.write_text(s)
    must(sha(upstream)==h,'original source unmodified')
    must(not (r/'build/reference-fixture-program').exists(),'unexpected executable')
    actual=json.loads((receipt/'resumed-work-manifest.json').read_text())
    orig_sem={k:v for k,v in original.items() if sem_key(k,v)}
    new_sem={k:v for k,v in actual.items() if sem_key(k,v)}
    added=sorted(set(new_sem)-set(orig_sem));absent=sorted(set(orig_sem)-set(new_sem))
    diffs={k:{"before":orig_sem[k],"after":new_sem[k]} for k in sorted(set(orig_sem)&set(new_sem)) if orig_sem[k]!=new_sem[k]}
    whole_delta=sorted(k for k in set(original)|set(actual) if original.get(k)!=actual.get(k))
    recovered={k:actual.get(k) for k in missing}
    report={"source":BASE,"original_work_sha":WORK_SHA,"original_manifest_sha":MANIFEST_SHA,
       "full_source_identity":True,"same_dependency_manifest":True,"initial_full_work_verified":True,
       "same_logical_flags":True,"intentional_missing_records":missing,"recovered_records":recovered,
       "both_missing_actual_bytes_exact":all(recovered[k]==original[k] for k in missing),
       "semantic_paths_before":len(orig_sem),"semantic_paths_after":len(new_sem),"semantic_added":added,
       "semantic_missing":absent,"semantic_mismatch":diffs,"every_semantic_path_byte_exact":not (added or absent or diffs),
       "complete_path_delta_names":whole_delta,"assembly_invoked":False,"target_execution":False,
       "full_listing_fit":"UNMEASURED","full_compiler_proof":False}
    save_json(receipt/'recovery-comparison.json',report)
    must(report['both_missing_actual_bytes_exact'],'missing real translation pair was not reproduced')
    must(report['every_semantic_path_byte_exact'],'actual checkpoint semantic outputs changed')
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],source)
    print(json.dumps({k:v for k,v in report.items() if k not in ['complete_path_delta_names','semantic_mismatch']},sort_keys=True),flush=True)
if __name__=='__main__':
    if sys.argv[1]=='observe':observe(Path(sys.argv[2]),Path(sys.argv[3]))
    else:main()
