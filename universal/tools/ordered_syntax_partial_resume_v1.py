#!/usr/bin/env python3
"""Graceful interruption after partial publication, using the verified prior syntax-only checkpoint."""
import json, shutil, sys, zipfile
from pathlib import Path

from reference_fixture_checkpoint import must, sha, save_json, pack, unpack, path_manifest
from reference_listing_prefix_recover import sem_key
from ordered_syntax_publication_full_v1 import (
    BOUND, HALF, PROTOCOL, initialize, load_inputs, canonical, validate_checkpoint,
    normalize, shell, check_index, check_files, verify_source,
)

OLD_RECEIPT_SHA="36ce05a4d78c6033a3862c4d3b8f2026afbbd9c4589c53b67e1ceaa295d458e4"
OLD_CHECKPOINT_SHA="b9155b9fdcb97b87ebd4d5c41ef956ab73deaf1a10a7bf4202b383c78548dd68"
EXPECTED_INDEX_SHA="1a8f614859762d6c712c6e8a308615423d56a60692044f02bea5df09f8d4f5f1"
PUBLICATION_STOP=31

def member(z,suffix):
    keys=[n for n in z.namelist() if n==suffix or n.endswith("/"+suffix)]
    must(len(keys)==1,"prior receipt member ambiguity: "+suffix)
    return keys[0]

def old_receipt(base,prior_receipt):
    must(prior_receipt.stat().st_size==625089 and sha(prior_receipt)==OLD_RECEIPT_SHA,"wrong verified prior receipt")
    with zipfile.ZipFile(prior_receipt) as z:
        must(z.testzip() is None and len(z.namelist())==1729 and len(set(z.namelist()))==1729,"prior receipt CRC/membership")
        def read(s): return z.read(member(z,s))
        def j(s): return json.loads(read(s))
        summary=j("summary.json")
        baseline=j("r1/products.json")
        plan=j("r1/order-plan.json")
        record=j("r3/checkpoint-identity.json")
        expected_index=read("r1/work/src/Lib.antt")
        stop_manifest=j("r3/checkpoint/manifest.json")
        must((base/"identity.json").read_bytes()==read("identity.json"),"prior and current source identity differ")
        must((base/"syntax-driver.sh").read_bytes()==read("syntax-driver.sh"),"ordinary syntax driver differs from verified prior run")
        must(summary["protocol"]==PROTOCOL and summary["same_raw_actual_product_bytes"] and
             summary["same_actual_product_manifests"] and summary["same_source_plan"],"prior exact gates not passed")
        must(all(row["official_checks_passed"]==BOUND and row["historical_non_index_semantic_rows_match"]==659
                 and not row["legacy_byte_comparator_passed"] for row in summary["trials"]),"prior syntax acceptance missing")
        must(len(summary["trials"])==3 and len(baseline)==660,"wrong prior gate size")
        must(baseline==j("r2/products.json")==j("r3/products.json"),"prior semantic maps differ")
        must(plan==j("r2/order-plan.json")==j("r3/order-plan.json"),"prior plans differ")
        keys=plan["tasks"]
        must(plan["protocol"]==PROTOCOL and len(keys)==len(set(keys))==BOUND and
             plan["declaration_events"]==["Step"+n for n in keys]+keys,"prior publication plan")
        must(len(expected_index.splitlines())==126 and
             baseline["src/Lib.antt"]["sha"]==EXPECTED_INDEX_SHA,"prior index identity")
        must(expected_index=="".join("pub mod "+n+"\n" for n in plan["declaration_events"]).encode(),"prior raw index plan differs")
    return baseline,plan,record,stop_manifest,expected_index

def import_stopped(outer,dest,record):
    must(outer.stat().st_size==2473705 and sha(outer)==OLD_CHECKPOINT_SHA,"wrong original stopped artifact")
    dest.mkdir()
    with zipfile.ZipFile(outer) as z:
        must(z.testzip() is None and len(z.namelist())==2,"prior stopped ZIP CRC/membership")
        for key in ("manifest.json","work.tar.gz"):
            name=member(z,key)
            cap=4*1024**2 if key=="manifest.json" else 96*1024**2
            must(z.getinfo(name).file_size<=cap,"stopped member cap")
            with z.open(name) as f,(dest/key).open("xb") as g: shutil.copyfileobj(f,g,1024*1024)
    must(sha(dest/"manifest.json")==record["manifest_sha"] and sha(dest/"work.tar.gz")==record["archive_sha"],
         "prior stopped inner hashes")

def semantic(table):
    return {k:v for k,v in table.items() if sem_key(k,v)}

def verify_publication_prefix(work,actual,baseline,plan,count):
    must(0<=count<=BOUND,"invalid publication count")
    expected={k:v for k,v in baseline.items() if k not in {"src/"+n+".antt" for n in plan["tasks"][count:]}}
    observed=semantic(actual)
    must(set(observed)==set(expected),"partial semantic membership differs")
    must(all(observed[k]==expected[k] for k in expected if k!="src/Lib.antt"),"partial ordinary input/output bytes differ")
    check_index(work,plan,BOUND+count)
    return len(expected)

def publish_partial(base,source,prior_cold,prior_receipt,prior_outer):
    _,historical=load_inputs(base,source,prior_cold)
    baseline,plan,old_record,old_manifest,expected_index=old_receipt(base,prior_receipt)
    directory=base/"publication";directory.mkdir()
    saved=directory/"prior-checkpoint";import_stopped(prior_outer,saved,old_record)
    work=directory/"before-interruption";cache=directory/"fresh-stage-cache"
    logs=directory/"first-logs";logs.mkdir()
    actual=unpack(saved,work)
    must(actual==old_manifest,"original stopped membership differs from prior receipt")
    validate_checkpoint(base,plan,old_record,saved,actual)
    check_index(work,plan,BOUND)
    must(not cache.exists(),"first cache was not fresh")
    remaining=[n for n in plan["tasks"] if n not in old_record["completed"]]
    must(len(remaining)==BOUND-HALF and all(not (work/n).exists() for n in remaining),"unexpected prior remainder")
    completion=normalize(base,source,work,cache,logs,plan,remaining,2,historical)
    must(set(completion)==set(remaining),"remaining actual normalizations incomplete")
    # All 63 normalized outputs and all 63 Step definitions must be intact before publishing.
    actual,_=path_manifest(work)
    verify_publication_prefix(work,actual,baseline,plan,0)
    for i,name in enumerate(plan["tasks"][:PUBLICATION_STOP],1):
        shell(base,source,work,cache,logs,"publish",name)
        check_index(work,plan,BOUND+i)
    actual,_=path_manifest(work)
    count=verify_publication_prefix(work,actual,baseline,plan,PUBLICATION_STOP)
    checkpoint=directory/"partial-checkpoint";checkpoint.mkdir()
    must(pack(work,checkpoint)==actual,"partial checkpoint mutated while packing")
    save_json(directory/"partial-checkpoint-identity.json",{
        "protocol":PROTOCOL,"input_identity_sha":sha(base/"identity.json"),"plan_sha":canonical(plan),
        "prior_receipt_sha":sha(prior_receipt),"prior_stopped_archive_sha":OLD_CHECKPOINT_SHA,
        "prior_new_protocol_semantic_manifest_sha":canonical(baseline),
        "manifest_sha":sha(checkpoint/"manifest.json"),"archive_sha":sha(checkpoint/"work.tar.gz"),
        "partial_index_sha":sha(work/"src/Lib.antt"),"published_results":PUBLICATION_STOP,
        "total_declarations":BOUND+PUBLICATION_STOP,"actual_partial_semantic_rows":count,
        "prior_normalizations_reused":HALF,"new_normalizations":completion,
        "all_normalizations_complete":True,"result_syntax_checks_pending":BOUND})
    print("Graceful stop: 63 Step definitions, 31 published result modules, 32 unpublished results.",flush=True)

def validate_partial(base,prior_receipt,baseline,plan,record,checkpoint,actual):
    must(record["protocol"]==PROTOCOL and record["plan_sha"]==canonical(plan),"wrong publication plan")
    must(record["input_identity_sha"]==sha(base/"identity.json"),"different source identity")
    must(record["prior_receipt_sha"]==sha(prior_receipt) and
         record["prior_new_protocol_semantic_manifest_sha"]==canonical(baseline) and
         record["prior_stopped_archive_sha"]==OLD_CHECKPOINT_SHA,"prior verified baseline differs")
    must(record["published_results"]==PUBLICATION_STOP and record["total_declarations"]==BOUND+PUBLICATION_STOP,
         "unexpected publication checkpoint count")
    must(record["all_normalizations_complete"] and record["prior_normalizations_reused"]==HALF and
         len(record["new_normalizations"])==BOUND-HALF and
         set(record["new_normalizations"])==set(plan["tasks"][HALF:]),"normalized task identities differ")
    must(record["manifest_sha"]==sha(checkpoint/"manifest.json") and
         record["archive_sha"]==sha(checkpoint/"work.tar.gz"),"partial archive/manifest differs")
    must(actual==json.loads((checkpoint/"manifest.json").read_text()),"partial manifest bytes differ")
    must(actual["src/Lib.antt"]["sha"]==record["partial_index_sha"],"partial index differs")

def resume_publication(base,source,prior_cold,prior_receipt):
    identity,historical=load_inputs(base,source,prior_cold)
    baseline,plan,old_record,old_manifest,expected_index=old_receipt(base,prior_receipt)
    directory=base/"publication"
    checkpoint=directory/"partial-checkpoint"
    record=json.loads((directory/"partial-checkpoint-identity.json").read_text())
    work=directory/"after-restore";cache=directory/"fresh-resume-cache"
    logs=directory/"resumed-logs";logs.mkdir()
    must(not cache.exists(),"resumed cache was not fresh")
    actual=unpack(checkpoint,work)
    validate_partial(base,prior_receipt,baseline,plan,record,checkpoint,actual)
    count=verify_publication_prefix(work,actual,baseline,plan,PUBLICATION_STOP)
    must(count==record["actual_partial_semantic_rows"],"partial semantic count differs")
    # These are benign metadata validation controls on copies, not modified source or a crashed process.
    rejected={}
    for label,bad,rows in [
        ("wrong-publication-count",{**record,"published_results":PUBLICATION_STOP-1},actual),
        ("wrong-plan",{**record,"plan_sha":"wrong"},actual),
        ("wrong-source",{**record,"input_identity_sha":"wrong"},actual),
        ("different-baseline",{**record,"prior_new_protocol_semantic_manifest_sha":"wrong"},actual),
        ("wrong-archive",{**record,"archive_sha":"wrong"},actual),
        ("wrong-index",{**record,"partial_index_sha":"wrong"},actual),
        ("different-copy-manifest",record,{**actual,"src/Lib.antt":{**actual["src/Lib.antt"],"sha":"wrong"}})]:
        try: validate_partial(base,prior_receipt,baseline,plan,bad,checkpoint,rows)
        except ValueError as exc: rejected[label]=str(exc)
        else: raise ValueError("negative accepted: "+label)
    save_json(directory/"negative-controls.json",rejected)
    for i,name in enumerate(plan["tasks"][PUBLICATION_STOP:],PUBLICATION_STOP+1):
        shell(base,source,work,cache,logs,"publish",name)
        check_index(work,plan,BOUND+i)
    for name in plan["tasks"]: shell(base,source,work,cache,logs,"check",name)
    final,_=path_manifest(work)
    new_sem=semantic(final);old_sem=semantic(historical)
    must(len(new_sem)==660 and new_sem==baseline,"restored full semantic map differs from verified prior version")
    must(set(new_sem)==set(old_sem) and all(new_sem[k]==old_sem[k] for k in old_sem if k!="src/Lib.antt"),
         "original historical non-index semantic rows differ")
    must((work/"src/Lib.antt").read_bytes()==expected_index and sha(work/"src/Lib.antt")==EXPECTED_INDEX_SHA,
         "actual final new-version index bytes differ")
    complete=directory/"complete";complete.mkdir()
    must(pack(work,complete)==final,"completed work archive changed")
    save_json(directory/"products.json",new_sem)
    summary={
        "protocol":PROTOCOL,"ordinary_syntax_tasks":BOUND,"restored_after_partial_publication":True,
        "prior_verified_checkpoint_reused":True,"prior_normalizations_reused":HALF,
        "new_normalizations_executed":BOUND-HALF,"published_before_stop":PUBLICATION_STOP,
        "declarations_before_stop":BOUND+PUBLICATION_STOP,"published_after_restore":BOUND-PUBLICATION_STOP,
        "partial_checkpoint_manifest_sha":record["manifest_sha"],"partial_checkpoint_archive_sha":record["archive_sha"],
        "partial_checkpoint_semantic_rows":count,"full_manifest_sha":sha(complete/"manifest.json"),
        "full_archive_sha":sha(complete/"work.tar.gz"),"final_new_index_sha":sha(work/"src/Lib.antt"),
        "all_prior_new_protocol_semantic_rows_match":len(new_sem),"all_historical_non_index_rows_match":659,
        "official_checks_passed":BOUND,"negative_controls":rejected,
        "legacy_byte_comparator_passed":new_sem==old_sem,"legacy_comparator_changed":False,
        "ordinary_graceful_stop_only":True,"arbitrary_crash_recovery_established":False,
        "target_assembly_codegen_or_full_proof_invoked":False}
    save_json(base/"summary.json",summary)
    print(json.dumps(summary,indent=2),flush=True)
    verify_source(source,identity)

if __name__=="__main__":
    mode=sys.argv[1]
    base,source,original,prior_cold,prior_receipt,prior_outer=map(lambda v:Path(v).resolve(),sys.argv[2:8])
    if mode=="init":
        initialize(base,source,original,prior_cold)
        old_receipt(base,prior_receipt)
    elif mode=="stop":
        publish_partial(base,source,prior_cold,prior_receipt,prior_outer)
    elif mode=="resume":
        resume_publication(base,source,prior_cold,prior_receipt)
    else: raise ValueError("unsupported ordinary syntax publication operation")
