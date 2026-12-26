#!/usr/bin/env python3
"""Two independent witnesses for the actual ordinary completed-names boundary.

Only observe raw Lib.antt and the names-phase manifest, then stop. This
diagnostic never restores a checkpoint, invokes later compiler phases,
normalizes output, or weakens the existing semantic comparator.
"""
import json
import os
import stat
import sys
from pathlib import Path

from reference_fixture_checkpoint import BASE, CAP_CONTENT, must, path_manifest, run, save_json, sha
from reference_listing_prefix_size import monitored, CACHE_CAP
from reference_listing_prefix_recover import PRE_ASSEMBLY_CALL
from reference_listing_prefix_phase_checkpoint import (
    NAMES_ANCHOR, cold_metadata, prepare, assert_names_only, compare,
)

RAW = 'src/Lib.antt'
PRIOR_REJECTED_SHA = 'f86d0d2465cb9e4717ae4ab1f31b8c3d742dd877f7de7bbdc0a1b9982c9cceb0'

def raw_witness(work, receipt, completed_names):
    must(work.name == 'reference-fixture-work', 'unexpected WORK')
    p = work / RAW
    st = p.lstat()
    must(stat.S_ISREG(st.st_mode) and st.st_size <= CAP_CONTENT, 'unexpected Lib.antt shape')
    dest = receipt / ('Lib.antt' if completed_names else 'partial-Lib.antt')
    # Preserve exactly the bytes observed, before any comparison.
    original = p.read_bytes()
    with dest.open('xb') as f:
        f.write(original)
    mode = stat.S_IMODE(st.st_mode)
    dest.chmod(mode)
    digest = sha(dest)
    must(len(original) == st.st_size and sha(p) == digest, 'Lib.antt changed during raw observation')
    row = {'type': 'file', 'mode': mode, 'size': len(original), 'sha': digest}
    save_json(receipt / ('raw-witness.json' if completed_names else 'partial-raw-witness.json'), {
        'path': RAW, 'archive_member': dest.name, 'record': row,
        'observed_at_completed_names_boundary': completed_names,
        'source': BASE, 'label': os.environ['WITNESS_LABEL'],
        'workflow_run': os.environ['GITHUB_RUN_ID'], 'workflow_attempt': os.environ['GITHUB_RUN_ATTEMPT'],
        'old_raw_bytes_recovered': False,
    })
    return row

def witness(work, receipt):
    row = raw_witness(work, receipt, True)
    manifest, size = path_manifest(work)
    save_json(receipt / 'captured-work-manifest.json', manifest)
    assert_names_only(work, manifest)
    must(manifest[RAW] == row, 'raw witness differs from completed names manifest')
    save_json(receipt / 'captured-boundary.json', {
        'actual_completed_names': True, 'actual_pre_mir': True, 'mir_modules': 0,
        'named_modules': 4, 'actual_paths': len(manifest), 'work_raw_bytes': size,
        'assembly_invoked': False, 'target_execution': False, 'full_compiler_proof': False,
    })

def capture(source, stage0, prior, receipt):
    cold = cold_metadata(prior)
    r, inp, env, work, cache, identity = prepare(source, stage0, cold)
    save_json(receipt / 'capture-inputs.json', {
        'identity': identity, 'stage0_input_artifact_sha': sha(stage0),
        'listing_prefix_rows': cold[3]['listing_prefix_rows'],
        'source_file_count': len(cold[3]['all_exact_rt']),
        'source_files_exactly_verified': True,
        'fresh_work_and_cache': True,
        'witness_label': os.environ['WITNESS_LABEL'],
    })
    (receipt / 'fixture.rt').write_bytes((inp / 'main.rt').read_bytes())
    (receipt / 'crates').write_bytes((inp / 'crates').read_bytes())
    upstream = r / 'reference/stage0/stage0.sh'
    original = upstream.read_bytes()
    names_anchor = NAMES_ANCHOR.encode()
    assembly_anchor = PRE_ASSEMBLY_CALL.encode()
    must(original.count(names_anchor) == 1 and original.count(assembly_anchor) == 1, 'original phase anchors changed')
    observe_line = b'python3 "$WITNESS_DRIVER" witness "$PWD" "$WITNESS_RECEIPT"\nexit 0\n'
    unreachable = b'echo "unexpected assembly boundary during names-only witness" >&2\nexit 97\n'
    instrumented = original.replace(names_anchor, observe_line).replace(assembly_anchor, unreachable)
    must(instrumented.replace(observe_line, names_anchor).replace(unreachable, assembly_anchor) == original,
         'unexpected upstream modification')
    (receipt / 'observed-witness-stage0.sh').write_bytes(instrumented)
    env.update(WITNESS_DRIVER=str(Path(__file__).resolve()), WITNESS_RECEIPT=str(receipt))
    upstream.write_bytes(instrumented)
    try:
        monitored(['bash', 'reference/stage0/stage0.sh', '--unproved', str(inp / 'crates'),
                   str(r / 'build/reference-fixture-program')], r, env, work, cache, receipt)
    except Exception:
        # Preserve any incomplete raw record as partial evidence only; never
        # substitute it for an actual completed-names witness.
        if not (receipt / 'Lib.antt').exists() and (work / RAW).is_file():
            raw_witness(work, receipt, False)
        raise
    finally:
        upstream.write_bytes(original)
    must(sha(upstream) == identity['stage0_sha'] and not (r / 'build/reference-fixture-program').exists(),
         'unexpected source or executable')
    term = json.loads((receipt / 'termination.json').read_text())
    must(term['work_apparent_bytes'] <= CAP_CONTENT and term['cache_apparent_bytes'] <= CACHE_CAP,
         'final measured resource cap')
    saved = json.loads((receipt / 'captured-work-manifest.json').read_text())
    must(saved == path_manifest(work)[0], 'names boundary changed after stopping')
    assert_names_only(work, saved)
    row = json.loads((receipt / 'raw-witness.json').read_text())['record']
    must(saved[RAW] == row and sha(receipt / 'Lib.antt') == row['sha'],
         'captured raw witness did not survive exact')
    run(['git', 'diff', '--exit-code', 'HEAD', '--', 'rattle', 'antt', 'x86-model'], source)
    report = compare(cold[0], saved)
    report.update({
        'raw_witness_sha': row['sha'], 'old_cold_names_manifest_sha': cold[2],
        'old_cold_raw_sha': cold[0][RAW]['sha'], 'old_rejected_raw_sha': PRIOR_REJECTED_SHA,
        'matches_cold_raw_digest': row['sha'] == cold[0][RAW]['sha'],
        'matches_rejected_raw_digest': row['sha'] == PRIOR_REJECTED_SHA,
        'historical_raw_bytes_not_in_prior_receipts': True,
        'new_independent_witness_not_historical_raw': True,
        'assembly_invoked': False, 'target_execution': False, 'full_compiler_proof': False,
    })
    save_json(receipt / 'capture-comparison.json', report)
    must(report['all_semantic_bytes_exact'], 'capture semantic names phase differs from original')

if __name__ == '__main__':
    mode = sys.argv[1]
    paths = [Path(x).resolve() for x in sys.argv[2:]]
    if mode == 'witness':
        witness(*paths)
    elif mode == 'capture':
        receipt = paths[3]
        receipt.mkdir(exist_ok=False)
        try:
            capture(*paths)
        except Exception as e:
            save_json(receipt / 'stop.json', {'status': 'NOT_VERIFIED', 'failure_type': type(e).__name__,
                       'reason': str(e), 'full_compiler_proof': False})
            raise
    else:
        raise ValueError('unexpected mode')
