"""Matched cold frontend trials. No assembler, codegen, target runtime, or theorem check."""
import json, os, platform, shutil, sys, time, zipfile
from pathlib import Path
from reference_fixture_checkpoint import must, path_manifest, pack, save_json, sha, run
from reference_listing_prefix_size import monitored
from reference_listing_prefix_phase_checkpoint import cold_metadata, prepare, assert_names_only, compare
from reference_listing_prefix_recover import PRE_ASSEMBLY_CALL
P = Path
anchors = {'syntax': '# Names, a crate at a time.\n', 'names': '# MIR, in batches of items.\n', 'premachine': PRE_ASSEMBLY_CALL}
def now(): return time.monotonic_ns()
def phase(label, work, out):
    start = now()
    m, size = path_manifest(work)
    if label == 'names': assert_names_only(work, m)
    if label == 'premachine':
        must('src/Whole.antt' in m and 'statics' in m and 'Count' not in m and not any(work.glob('Piece*')), 'not the pre-assembly boundary')
    shutil.copyfile(work/'src/Lib.antt', out/(label+'-Lib.antt'))
    save_json(out/(label+'-paths.json'), m)
    save_json(out/(label+'-clock.json'), {'at':start,'observed_until':now(),'bytes':size})
def trial(source, stage0, prior, out, ck, workers):
    must(workers in (1,2), 'invalid worker count')
    start=now(); cold=cold_metadata(prior)
    r, inp, env, work, cache, identity=prepare(source,stage0,cold)
    env['JOBS']=str(workers)
    save_json(out/'inputs.json',dict(identity=identity,actual_jobs=workers,job_memory=env['JOB_MEMORY'],cpu=platform.machine(),cpu_model=next((s.split(':')[-1].strip() for s in P('/proc/cpuinfo').read_text().splitlines() if s.startswith('model name')),None),cpu_available=len(os.sched_getaffinity(0)),machine=os.environ['RUNNER_NAME'],image=os.environ.get('ImageVersion'),cache='fresh process cache; OS file cache not reset',run_id=os.environ['GITHUB_RUN_ID']))
    # The underlying each routine falls back to serial. JOB_MEMORY is unchanged;
    # the original one-worker path does not apply a parallel child memory limit.
    upstream=r/'reference/stage0/stage0.sh'; original=upstream.read_bytes()
    script=original
    for k,v in anchors.items():
        token=v.encode(); must(original.count(token)==1, 'boundary changed: '+k)
        replacement=('python3 "$BENCH_DRIVER" phase '+k+' "$PWD" "$BENCH_OUT"\n').encode()
        script=script.replace(token,replacement+(b'exit 0\n' if k=='premachine' else token))
    must(PRE_ASSEMBLY_CALL.encode() not in script, 'assembler still reachable')
    env.update(BENCH_DRIVER=str(P(__file__).resolve()),BENCH_OUT=str(out))
    upstream.write_bytes(script)
    t0=now()
    try:
        monitored(['bash','reference/stage0/stage0.sh','--unproved',str(inp/'crates'),str(r/'build/reference-fixture-program')],r,env,work,cache,out)
    finally: upstream.write_bytes(original)
    stop=now()
    run(['git','diff','--exit-code','HEAD','--','rattle','antt','x86-model'],source)
    must(sha(upstream)==identity['stage0_sha'] and not (r/'build/reference-fixture-program').exists(),'unexpected source or target')
    with zipfile.ZipFile(prior) as f: syntax=json.loads(f.read('after-syntax-manifest.json'))
    verdict={}; durations={}; last=t0
    for k,historical in [('syntax',syntax),('names',cold[0]),('premachine',cold[1])]:
        current=json.loads((out/(k+'-paths.json')).read_text())
        verdict[k]=compare(historical,current)
        clock=json.loads((out/(k+'-clock.json')).read_text())
        durations[k]=(clock['at']-last)/1e9
        last=clock['observed_until']
    t=now()
    must(pack(work,ck)==current,'complete checkpoint changed')
    save_json(out/'comparison.json',verdict)
    save_json(out/'result.json',dict(workers=workers,frontend_seconds=(stop-t0)/1e9,phase_seconds=durations,
        input_preparation_seconds=(t0-start)/1e9,checkpoint_pack_seconds=(now()-t)/1e9,
        checkpoint_bytes=(ck/'work.tar.gz').stat().st_size,checkpoint_sha=sha(ck/'work.tar.gz'),
        ordered_output_exact=all(v['all_semantic_bytes_exact'] for v in verdict.values()),target_ran=False,assembly_ran=False,full_compiler_proof=False))
if __name__=='__main__':
    if sys.argv[1]=='phase': phase(sys.argv[2],P(sys.argv[3]),P(sys.argv[4]))
    else:
        source,stage0,prior,out,ck=(P(x).resolve() for x in sys.argv[2:7])
        out.mkdir(); ck.mkdir()
        trial(source,stage0,prior,out,ck,int(sys.argv[7]))
