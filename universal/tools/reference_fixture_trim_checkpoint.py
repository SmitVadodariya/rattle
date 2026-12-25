#!/usr/bin/env python3
"""Test a derived, smaller real input checkpoint against the unchanged completed reference fixture.
Never claim equivalence unless the existing exact comparator passes all original checks.
"""
import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from reference_fixture_checkpoint import must, sha, save_json, unpack, pack, path_manifest, run, BASE, resume

CONTROL_ID = 17875725353
CONTROL_SHA = "8fecb18c16b89917b775e01282f89628fcbdcda9d225043cdcd428c2caec7a5d"
CONTROL_SIZE = 36867583
CONTROL_PROGRAM = "9487da02a56ba3a545b6c80234b775bdbf0edac30989b7fa476058e3a7e3fb9d"
CONTROL_RAW = 431877353
EXACT_COUNT = 13
# No lexical graph pruning, no stale evaluation/cache state, no changed module bytes:
# all src, exact project imports, and the six non-module records the original suffix
# or its complete-evidence comparator needs (no prior completed Pieces).
ROOT_FILES = {"antt-project.json","Count","statics","stubs","items","Layout","skipped"}

def extract_checked(original, directory):
    must(original.stat().st_size==CONTROL_SIZE and sha(original)==CONTROL_SHA,'not original control artifact')
    wanted={"control.json","manifest.json","mounts.json","work.tar.gz"}
    directory.mkdir()
    with zipfile.ZipFile(original) as z:
        must(z.testzip() is None,'original artifact CRC')
        must(len(z.namelist())==len(set(z.namelist())) and wanted.issubset(z.namelist()),'control member membership')
        for name in sorted(wanted):
            with z.open(name) as stream,(directory/name).open('xb') as out:
                shutil.copyfileobj(stream,out,1024*1024)

def main():
    source, original_stage0, original_control, predecessor_comparison, receipt, checkpoint = [Path(x).resolve() for x in sys.argv[1:]]
    receipt.mkdir(exist_ok=False);checkpoint.mkdir(exist_ok=False)
    tmp=receipt.parent/'trim-input'
    extract_checked(original_control,tmp)
    record=json.loads((tmp/'control.json').read_text())
    predecessor=json.loads(predecessor_comparison.read_text())
    must(predecessor['full_byte_comparison'] and not predecessor['bad'] and not predecessor['full_compiler_proof'],'previous gate not verified')
    must(record['source']==BASE and record['count']==EXACT_COUNT and record['complete']['program']==CONTROL_PROGRAM,'wrong fixture result')
    must(record['complete']==predecessor['control'],'control result diverges from archived comparison')
    must(sha(tmp/'work.tar.gz')==record['snapshot_sha'] and sha(tmp/'manifest.json')==record['manifest_sha'],'source snapshot digest')
    restored=receipt.parent/'original-full-work'
    full=unpack(tmp,restored)
    raw_size=sum(r['size'] for r in full.values() if r['type']=='file')
    must(raw_size==CONTROL_RAW and len(full)==3064,'full snapshot sizing not identical')
    retained={k:v for k,v in full.items() if k=='src' or k.startswith('src/') or k in ROOT_FILES}
    must(ROOT_FILES.issubset(retained) and retained['src']['type']=='dir' and 'src/Whole.antt' in retained,'missing original required input')
    selected=receipt.parent/'retained-work'
    selected.mkdir()
    for name,row in retained.items():
        dst=selected/name
        if row['type']=='dir':
            dst.mkdir();dst.chmod(row['mode'])
        else:
            must(row['type']=='file','unexpected original checkpoint member')
            shutil.copy2(restored/name,dst)
    verified,n=path_manifest(selected)
    must(verified==retained,'retained files not exact originals')
    must(pack(selected,checkpoint)==retained,'new checkpoint changed retained inputs')
    for f in ('mounts.json',):
        shutil.copyfile(tmp/f,checkpoint/f)
    # Preserve original receipt separately; only the derived checkpoint digest fields
    # in the resume harness input change. All expected output bytes and flags are inherited.
    shutil.copyfile(tmp/'control.json',receipt/'original-control.json')
    shutil.copyfile(checkpoint/'manifest.json',receipt/'retained-manifest.json')
    original_hash=record['snapshot_sha']; original_manifest=record['manifest_sha']
    derived=dict(record,snapshot_sha=sha(checkpoint/'work.tar.gz'),manifest_sha=sha(checkpoint/'manifest.json'))
    save_json(checkpoint/'control.json',derived)
    shutil.copyfile(checkpoint/'control.json',receipt/'derived-control.json')
    stats={"source":BASE,"artifact":CONTROL_ID,"outer_control_sha256":CONTROL_SHA,
           "retained_root_files":sorted(ROOT_FILES),"original_total_paths":len(full),"retained_paths":len(retained),
           "original_raw_bytes":raw_size,"retained_raw_bytes":n,
           "original_gzip_bytes":(tmp/'work.tar.gz').stat().st_size,"derived_gzip_bytes":(checkpoint/'work.tar.gz').stat().st_size,
           "original_snapshot_sha256":original_hash,"derived_snapshot_sha256":derived['snapshot_sha'],
           "original_manifest_sha256":original_manifest,"derived_manifest_sha256":derived['manifest_sha'],
           "removed_paths":sorted(set(full)-set(retained))}
    save_json(receipt/'sizing.json',stats)
    print(json.dumps({k:v for k,v in stats.items() if k!='removed_paths'},sort_keys=True),flush=True)
    must(n<raw_size,'no reduction actually measured')
    # This invokes the existing exact comparator and its pinned source, module,
    # target/proof, count, per-piece bytes, original join and allowlist gates.
    # The actual control was on another runner; derivation occurs on this fresh
    # runner from its checked bytes, before locally restoring the smaller archive.
    resumed=receipt/'resumed';resumed.mkdir()
    must(subprocess.check_output(['git','rev-parse','HEAD'],cwd=source,text=True).strip()==BASE,'source HEAD pin')
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],source)
    resume(source/'rattle', original_stage0, checkpoint, resumed)
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],source)
    c=json.loads((resumed/'comparison.json').read_text())
    must(c['full_byte_comparison'] and not c['bad'] and c['original_allowlists_checked'] and c['target_and_compiled_rechecked'] and not c['full_compiler_proof'],'minimum checkpoint comparator')
    must(c['control']==predecessor['control'] and c['resumed']['program']==CONTROL_PROGRAM,'not same control')
    save_json(receipt/'verdict.json',{"trimmed_fixture_inputs_sufficient":True,"original_and_trimmed_outputs_byte_equal":True,
          "piece_count":EXACT_COUNT,"source_pin":BASE,"full_listing_fit":"UNMEASURED","full_compiler_proof":False,
          "executable_invoked":False,"actual_original_control_cross_runner":True,
          "trimmed_archive_restored_after_derivation_on_this_runner":True})
if __name__=='__main__': main()
