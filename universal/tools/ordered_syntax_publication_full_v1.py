#!/usr/bin/env python3
"""All 63 real ordinary syntax/parse tasks of the pinned three-crate fixture ONLY."""
from concurrent.futures import ThreadPoolExecutor, as_completed
import hashlib, json, os, re, shutil, signal, subprocess, sys, time, zipfile
from pathlib import Path
from reference_fixture_checkpoint import BASE, must, sha, save_json, path_manifest, pack, unpack, env_for
from reference_listing_prefix_phase_checkpoint import cold_metadata, prepare
from reference_listing_prefix_recover import sem_key

PROTOCOL="ordered-syntax-publication-v1"
BOUND=63
HALF=31

def segment(text,start,end):
    must(text.count(start)==text.count(end)==1,"pinned source anchor changed")
    a,b=text.index(start),text.index(end)
    must(a<b,"source segment order")
    return text[a:b]

def canonical(obj):
    return hashlib.sha256(json.dumps(obj,sort_keys=True,separators=(",",":")).encode()).hexdigest()

def make_driver(r,dst):
    stage=(r/"reference/stage0/stage0.sh").read_text()
    modules=(r/"bootstrap/modules.sh").read_text()
    setup=segment(stage,'sed "s|:',"# The backend's proof")
    helpers=segment(stage,'# Writes "104','# Syntax, in batches')
    batch=segment(stage,'# Syntax, in batches','parse() {')
    parse=segment(stage,'parse() {','export -f with_strings')
    term=segment(parse,'  local sources\n','  "$ANTT" check')
    old='| step "$1" Parsed'
    must(term.count(old)==1,"official parse Step declaration changed")
    term=term.replace(old,'| define "Step$1" Parsed')
    check=segment(parse,'  "$ANTT" check','\n}\n')
    normal=segment(modules,'  '+chr(36)+'{TIME:-} "$ANTT" nf','\n}\n\n# each FUNCTION')
    script=('set -euo pipefail\nshopt -s inherit_errexit\n'
            'here="$1/reference/stage0"\nmanifest="$2"\nmode="$3"\n'
            'mkdir -p "$WORK/src"\ncd "$WORK"\nexport imports="$here/imports"\n'
            'source "$here/../../bootstrap/modules.sh"\n'+helpers+
            '\nmake_step() {\n'+term+'}\nnormalize() {\n'
            '  test -f "src/Step$1.antt"\n  grep -Fxq "pub mod Step$1" src/Lib.antt\n'
            '  test ! -e "$1"\n  room=4GiB\n'+normal+'\n}\nverify_result() {\n'+check+
            '\n}\ncase "$mode" in\nsetup)\n'+setup+batch+';;\n'
            'step) make_step "$4";;\nnormalize) normalize "$4";;\n'
            'publish) test -f "$4"; step "$4" Parsed </dev/null;;\n'
            'check) verify_result "$4";;\n*) exit 2;;\nesac\n')
    must("each parse" not in script and "# The backend's proof" not in script
         and "# Names, a crate at a time." not in script,"unexpected later execution path")
    dst.write_text(script)
    subprocess.run(["bash","-n",str(dst)],check=True)

def verify_source(source,identity):
    r=source/"rattle"
    must(subprocess.check_output(["git","rev-parse","HEAD"],cwd=source,text=True).strip()==BASE,"wrong source")
    must(sha(r/"reference/stage0/stage0.sh")==identity["stage0_sha"] and
         sha(r/"bootstrap/modules.sh")==identity["modules_sha"],"producer changed")
    must(sha(r/"build/reference-fixture-input/crates")==identity["dependencies_sha"],"inputs changed")
    subprocess.run(["git","diff","--exit-code","HEAD","--","rattle","antt","x86-model"],cwd=source,check=True)

def old_manifest(prior):
    cold_metadata(prior)
    with zipfile.ZipFile(prior) as z:
        return z.read("after-syntax-manifest.json")

def initialize(base,source,original,prior):
    base.mkdir()
    r,inp,env,work,cache,identity=prepare(source,original,cold_metadata(prior))
    identity["original_syntax_manifest_sha"]=hashlib.sha256(old_manifest(prior)).hexdigest()
    make_driver(r,base/"syntax-driver.sh")
    identity["syntax_driver_sha"]=sha(base/"syntax-driver.sh")
    identity["protocol"]=PROTOCOL
    save_json(base/"identity.json",identity)
    print("pinned source and immutable input identity verified",flush=True)

def load_inputs(base,source,prior):
    identity=json.loads((base/"identity.json").read_text())
    verify_source(source,identity)
    must(sha(base/"syntax-driver.sh")==identity["syntax_driver_sha"],"syntax harness changed")
    raw=old_manifest(prior)
    must(hashlib.sha256(raw).hexdigest()==identity["original_syntax_manifest_sha"],"syntax evidence differs")
    return identity,json.loads(raw)

def input_subset(table):
    return {k:v for k,v in table.items() if k=="antt-project.json" or k=="pieces" or k.startswith("pieces/")
            or re.fullmatch(r"Syntax[0-9]+_[a-z]+\.list",k)}

def check_files(current,prior,keys,where):
    for name in keys:
        must(name in current and name in prior and current[name]==prior[name],where+" mismatch: "+name)

def shell(base,source,work,cache,logs,mode,task=None):
    r=source/"rattle"
    env=env_for(r)
    env.update(WORK=str(work),ANTT_CACHE_DIR=str(cache),JOBS="1",JOB_MEMORY="4")
    path=logs/(mode+("-"+task if task else "")+".log")
    started=time.monotonic_ns()
    cmd=["timeout","--kill-after=10s","8m","bash",str(base/"syntax-driver.sh"),str(r),
         str(r/"build/reference-fixture-input/crates"),mode]
    if task: cmd.append(task)
    with path.open("xb") as output:
        proc=subprocess.Popen(cmd,cwd=r,env=env,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
        reason=None
        while proc.poll() is None:
            for folder,cap in ((work,768*1024**2),(cache,4*1024**3)):
                if folder.exists():
                    size=subprocess.run(["du","-sb",str(folder)],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,check=False)
                    if size.returncode==0 and int(size.stdout.split()[0])>cap:
                        reason="bounded workspace/cache cap"
                        break
            if reason:
                try: os.killpg(proc.pid,signal.SIGTERM)
                except ProcessLookupError: pass
                try: proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    try: os.killpg(proc.pid,signal.SIGKILL)
                    except ProcessLookupError: pass
                    proc.wait()
                break
            time.sleep(1)
    save_json(logs/(path.stem+"-timing.json"),{"start_ns":started,"end_ns":time.monotonic_ns(),"exit":proc.returncode,"bounded_stop_reason":reason})
    print(mode,task or "",proc.returncode,reason or "",flush=True)
    if reason or proc.returncode: raise ValueError("bounded syntax command failed: "+path.name+" "+str(reason))

def check_index(work,plan,count):
    expected="".join("pub mod "+n+"\n" for n in plan["declaration_events"][:count]).encode()
    must((work/"src/Lib.antt").read_bytes()==expected,"raw new-protocol index differs")

def start(base,source,prior,trial):
    identity,historical=load_inputs(base,source,prior)
    directory=base/trial;directory.mkdir()
    logs=directory/"logs";logs.mkdir()
    work=directory/"work";cache=directory/"cache"
    shell(base,source,work,cache,logs,"setup")
    current,_=path_manifest(work)
    must(input_subset(current)==input_subset(historical),"real source input pieces/list bytes differ")
    paths=sorted(k[:-5] for k in current if re.fullmatch(r"Syntax[0-9]+_[a-z]+\.list",k))
    must(len(paths)==len(set(paths))==63,"unexpected real syntax task count")
    keys=paths[:BOUND]
    plan={"protocol":PROTOCOL,"source":BASE,"input_manifest_sha":canonical(input_subset(current)),
          "tasks":keys,"declaration_events":["Step"+n for n in keys]+keys,
          "dependency":"all selected Step definitions published before normalization",
          "scope":"63 real syntax batches of three-crate fixture; no later phase"}
    save_json(directory/"order-plan.json",plan)
    for name in keys: shell(base,source,work,cache,logs,"step",name)
    check_index(work,plan,BOUND)
    check_files(path_manifest(work)[0],historical,["src/Step"+n+".antt" for n in keys],"real Step")
    return directory,work,cache,logs,plan,historical

def normalize(base,source,work,cache,logs,plan,names,workers,historical):
    check_index(work,plan,BOUND)
    with ThreadPoolExecutor(max_workers=workers) as pool:
        fs={pool.submit(shell,base,source,work,cache,logs,"normalize",n):n for n in names}
        completed=[]
        for f in as_completed(fs):
            f.result()
            shutil.copyfile(work/(fs[f]+".log"),logs/("raw-normalize-"+fs[f]+".log"))
            completed.append(fs[f])
    check_index(work,plan,BOUND)
    check_files(path_manifest(work)[0],historical,names+["src/Step"+n+".antt" for n in plan["tasks"]],"real normalization")
    return completed

def finish(base,source,directory,work,cache,logs,plan,historical,workers,completions,resumed):
    keys=plan["tasks"]
    for i,name in enumerate(keys,1):
        shell(base,source,work,cache,logs,"publish",name)
        check_index(work,plan,BOUND+i)
    for name in keys: shell(base,source,work,cache,logs,"check",name)
    current,_=path_manifest(work)
    must(input_subset(current)==input_subset(historical),"input mutation")
    check_index(work,plan,2*BOUND)
    expected=keys+["src/"+prefix+n+".antt" for n in keys for prefix in ("Step","")]
    check_files(current,historical,expected,"real final products")
    original_sem={k:v for k,v in historical.items() if sem_key(k,v)}
    actual_sem={k:v for k,v in current.items() if sem_key(k,v)}
    # New protocol gate only: preserve legacy comparator and original index bytes untouched.
    must(len(original_sem)==len(actual_sem)==660 and set(original_sem)==set(actual_sem),"full syntax semantic membership differs")
    must(all(actual_sem[k]==original_sem[k] for k in original_sem if k!="src/Lib.antt"),"historical non-index semantic rows differ")
    legacy_exact=actual_sem==original_sem  # report original exact semantic comparison without replacing its rule
    save_json(directory/"products.json",actual_sem)
    save_json(directory/"result.json",{"protocol":PROTOCOL,"scope":BOUND,"workers":workers,"resumed":resumed,
              "plan_sha":canonical(plan),"completion_order":completions,"original_product_bytes_match":True,
              "verified_actual_source_step_normalized_result_rows":len(expected),"new_index_sha":sha(work/"src/Lib.antt"),
              "historical_index_sha":original_sem["src/Lib.antt"]["sha"],"historical_non_index_semantic_rows_match":659,
              "legacy_byte_comparator_passed":legacy_exact,
              "official_checks_passed":len(keys),"legacy_reference_unchanged":True,"full_syntax_phase_of_fixture":True,"full_compiler_proof":False})
    out=directory/"complete";out.mkdir()
    must(pack(work,out)==current,"completed work archive changed")
    verify_source(source,json.loads((base/"identity.json").read_text()))

def cold_trial(base,source,prior,trial,workers):
    directory,work,cache,logs,plan,historical=start(base,source,prior,trial)
    complete=normalize(base,source,work,cache,logs,plan,plan["tasks"],workers,historical)
    finish(base,source,directory,work,cache,logs,plan,historical,workers,complete,False)

def stop_trial(base,source,prior):
    directory,work,cache,logs,plan,historical=start(base,source,prior,"r3")
    completed=normalize(base,source,work,cache,logs,plan,plan["tasks"][:HALF],2,historical)
    checkpoint=directory/"checkpoint";checkpoint.mkdir()
    pack(work,checkpoint)
    save_json(directory/"checkpoint-identity.json",{"protocol":PROTOCOL,"plan_sha":canonical(plan),
              "input_identity_sha":sha(base/"identity.json"),"archive_sha":sha(checkpoint/"work.tar.gz"),
              "manifest_sha":sha(checkpoint/"manifest.json"),"completed":completed,"index_sha":sha(work/"src/Lib.antt")})
    must(set(completed)==set(plan["tasks"][:HALF]),"wrong checkpoint")
    print("stop after 31 genuine normalizations; no result declarations",flush=True)

def validate_checkpoint(base,plan,record,path,actual):
    must(record["protocol"]==PROTOCOL and record["plan_sha"]==canonical(plan),"stale plan")
    must(record["input_identity_sha"]==sha(base/"identity.json"),"different source identity")
    must(record["manifest_sha"]==sha(path/"manifest.json") and record["archive_sha"]==sha(path/"work.tar.gz"),"checkpoint hash differs")
    must(actual==json.loads((path/"manifest.json").read_text()),"checkpoint manifest differs")
    must(len(record["completed"])==HALF and set(record["completed"])==set(plan["tasks"][:HALF]),"invalid completed identities")
    must(actual["src/Lib.antt"]["sha"]==record["index_sha"],"checkpoint index differs")

def resume_trial(base,source,prior):
    _,historical=load_inputs(base,source,prior)
    directory=base/"r3"
    plan=json.loads((directory/"order-plan.json").read_text())
    checkpoint=directory/"checkpoint"
    record=json.loads((directory/"checkpoint-identity.json").read_text())
    work=directory/"restored";cache=directory/"fresh-resumed-cache";logs=directory/"resumed-logs";logs.mkdir()
    actual=unpack(checkpoint,work)
    validate_checkpoint(base,plan,record,checkpoint,actual)
    check_index(work,plan,BOUND)
    must(not cache.exists(),"cache not cold")
    rejected={}
    for label,modified,rows in [
        ("stale-plan",{**record,"plan_sha":"wrong"},actual),
        ("wrong-input-identity",{**record,"input_identity_sha":"wrong"},actual),
        ("wrong-archive",{**record,"archive_sha":"wrong"},actual),
        ("duplicated-task",{**record,"completed":[plan["tasks"][0]]*HALF},actual),
        ("changed-file",record,{**actual,"src/Lib.antt":{**actual["src/Lib.antt"],"sha":"wrong"}}),
        ("wrong-index",{**record,"index_sha":"wrong"},actual)]:
        try: validate_checkpoint(base,plan,modified,checkpoint,rows)
        except ValueError as exc: rejected[label]=str(exc)
        else: raise ValueError("negative accepted: "+label)
    save_json(directory/"negative-controls.json",rejected)
    remaining=[n for n in plan["tasks"] if n not in record["completed"]]
    must(len(remaining)==BOUND-HALF and all(not (work/n).exists() for n in remaining),"unexpected resumed work")
    complete=normalize(base,source,work,cache,logs,plan,remaining,2,historical)
    finish(base,source,directory,work,cache,logs,plan,historical,2,record["completed"]+complete,True)

def summarize(base):
    rows=[json.loads((base/r/"result.json").read_text()) for r in ["r1","r2","r3"]]
    products=[json.loads((base/r/"products.json").read_text()) for r in ["r1","r2","r3"]]
    plan_equal=len({r["plan_sha"] for r in rows})==1
    exact=products[0]==products[1]==products[2]
    roots=[base/"r1/work",base/"r2/work",base/"r3/restored"]
    raw=all((roots[0]/k).read_bytes()==(roots[1]/k).read_bytes()==(roots[2]/k).read_bytes() for k in products[0] if products[0][k]["type"]=="file")
    report={"protocol":PROTOCOL,"real_independently_generated_results":True,"new_protocol_semantic_paths":len(products[0]),
            "scope":"63 ordinary syntax tasks, 126 declarations of the three-crate fixture; not full compiler",
            "trials":rows,"same_source_plan":plan_equal,"same_actual_product_manifests":exact,
            "same_raw_actual_product_bytes":raw,"legacy_comparator_changed":False,
            "negative_controls":json.loads((base/"r3/negative-controls.json").read_text()),
            "assembly_target_codegen_or_theorem_invoked":False,"full_compiler_proof":False}
    save_json(base/"summary.json",report)
    print(json.dumps(report,indent=2),flush=True)
    must(plan_equal and exact and raw,"new-protocol repeatability failed")

if __name__=="__main__":
    mode=sys.argv[1]
    base,source,original,prior=[Path(x).resolve() for x in sys.argv[2:6]]
    if mode=="init": initialize(base,source,original,prior)
    elif mode=="r1": cold_trial(base,source,prior,"r1",1)
    elif mode=="r2": cold_trial(base,source,prior,"r2",2)
    elif mode=="stop": stop_trial(base,source,prior)
    elif mode=="resume": resume_trial(base,source,prior)
    elif mode=="summarize": summarize(base)
    else: raise ValueError("unsupported syntax-only action")
