#!/usr/bin/env python3
"""Bounded ordinary-module publication prototype. Never invokes ANTT or a compiler."""
import argparse
import base64
from concurrent.futures import ThreadPoolExecutor, as_completed
from hashlib import sha256
import json
from pathlib import Path
import re
import tempfile
import zipfile
import zlib

MANIFEST_SHA = "20a68963853787d73c73406f0f0a9269a2241c6b9b4bb26cc5663e1b1afa9a9a"
RECEIPT_SHA = "89c725746765fa6f3645afe3506af5df5d60570fcb7b09543dcd72d172ecd301"
HISTORY_SHA = "d8a5b04b6676742f434ed6c7ee49c3469db4714f78e917721ee306193a1da497"

def digest(data):
    return sha256(data).hexdigest()

def encoded(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode("ascii")

def require(condition, why):
    if not condition:
        raise ValueError(why)

def atomic(path, data):
    staging = path.with_name(path.name + ".new")
    staging.write_bytes(data)
    staging.replace(path)

class Publisher:
    # Two phases derived solely from source task names:
    # stage and publish all independent definitions, then evaluate and publish results.
    def __init__(self, root, names, inputs_sha):
        self.root = root
        self.src = root / "src"
        self.plan = ["Step" + n for n in names] + names
        self.plan_sha = digest(encoded({"protocol":"phase-publisher-v1", "task_manifest_sha":inputs_sha, "events":self.plan}))
        self.index = self.src / "Lib.antt"
        self.ckpt = root / "checkpoint.json"
        self.published = []
        self.receipts = {}
        if self.ckpt.exists():
            state = json.loads(self.ckpt.read_bytes())
            require(state["plan_sha"] == self.plan_sha, "stale plan")
            self.published = state["published"]
            self.receipts = state["receipts"]
            require(self.published == self.plan[:len(self.published)], "non-prefix state")
            require(set(self.published).issubset(self.receipts) and set(self.receipts).issubset(self.plan), "invalid receipts")
            require(self.index.read_bytes() == self.index_bytes() and digest(self.index.read_bytes()) == state["index_sha"], "torn index/checkpoint")
            for name in self.published:
                require((self.src / (name + ".antt")).read_text(encoding="ascii") == self.receipts[name], "changed module")
            require(set(p.name for p in self.src.iterdir()) == {"Lib.antt"} | {n + ".antt" for n in self.published}, "unexpected staged file")
        else:
            self.src.mkdir()
            self.index.write_bytes(b"")
            self.save()

    def index_bytes(self):
        return "".join("pub mod " + n + "\n" for n in self.published).encode("ascii")

    def save(self):
        atomic(self.ckpt, encoded({"plan_sha":self.plan_sha, "published":self.published, "receipts":self.receipts,
                                  "index_sha":digest(self.index_bytes())}))

    def ingest(self, name, content):
        require(name in self.plan, "unexpected identity")
        require(name not in self.receipts, "duplicate identity")
        if not name.startswith("Step"):
            require("Step"+name in self.published, "Step isn't live")
        self.receipts[name] = content
        # Registration occurs as generation proceeds. No finishing-order sort and no rewriting against history.
        while len(self.published) < len(self.plan):
            next_name = self.plan[len(self.published)]
            if next_name not in self.receipts:
                break
            atomic(self.src / (next_name + ".antt"), self.receipts[next_name].encode("ascii"))
            with self.index.open("ab") as f:
                f.write(("pub mod " + next_name + "\n").encode("ascii"))
            self.published.append(next_name)
            self.save()  # controlled checkpoint on each completed generation event
        self.save()  # preserve out-of-order pending receipts

    def finish(self):
        require(self.published == self.plan and set(self.receipts)==set(self.plan), "missing identity")
        require(self.index.read_bytes() == self.index_bytes(), "changed index")
        return self.index.read_bytes()

def step_text(task, row):
    # Opaque test payload, not generated Rattle content.
    return encoded({"synthetic_step":task, "source_list_metadata":row}).decode("ascii")

def mock_normalizer(pub, task, row):
    # Read actual live declaration and ordinary module file before generating the result.
    visible = pub.index.read_bytes().splitlines()
    require(("pub mod Step" + task).encode("ascii") in visible, "Step declaration not visible")
    raw = (pub.src / ("Step"+task+".antt")).read_bytes()
    require(raw == step_text(task,row).encode("ascii"), "Step data not visible/intact")
    return task, encoded({"synthetic_result":task,"step_sha":digest(raw)}).decode("ascii")

def seed_steps(pub, names, rows):
    for task in names:
        pub.ingest("Step"+task, step_text(task, rows[task+".list"]))

def trial(root, names, rows, workers, reverse_delivery, resume):
    root.mkdir()
    pub = Publisher(root, names, MANIFEST_SHA)
    seed_steps(pub,names,rows)
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futures = [ex.submit(mock_normalizer,pub,n,rows[n+".list"]) for n in names]
        complete = [f.result() for f in as_completed(futures)]
    # Test adversarial arrival at publisher independently of runtime timing.
    by_name = dict(complete)
    delivery = [(n, by_name[n]) for n in (reversed(names) if reverse_delivery else names)]
    half = len(delivery)//2
    checkpoint = None
    for i,(n,payload) in enumerate(delivery):
        pub.ingest(n,payload)
        if resume and i == half:
            checkpoint = digest(pub.ckpt.read_bytes())
            pub = Publisher(root,names,MANIFEST_SHA)
    index = pub.finish()
    return {"workers":workers,"synthetic_normalizers_read_live_steps":len(complete),
            "reversed_receipt_delivery":reverse_delivery,"resume":resume,"resume_checkpoint_sha":checkpoint,
            "observed_completion_order":[n for n,_ in complete],
            "receipt_delivery_order":[n for n,_ in delivery],
            "index_sha":digest(index),"module_content_digests":{n:digest((pub.src/(n+".antt")).read_bytes()) for n in pub.plan},
            "plan_sha":pub.plan_sha},index

def negatives(root, names, rows):
    outcome = {}
    def expect(label, reason, test):
        try:
            test()
        except ValueError as exc:
            require(str(exc)==reason, "wrong negative outcome: "+label)
            outcome[label]=str(exc)
        else:
            raise ValueError("negative unexpectedly accepted: "+label)
    root.mkdir()
    pub=Publisher(root,names,MANIFEST_SHA)
    first=names[0]
    row=rows[first+".list"]
    expect("result_before_step","Step isn't live",lambda:pub.ingest(first,"invalid"))
    expect("unknown","unexpected identity",lambda:pub.ingest("unknown","invalid"))
    seed_steps(pub,names,rows)
    expect("duplicate","duplicate identity",lambda:pub.ingest("Step"+first,"different"))
    expect("missing_result","missing identity",pub.finish)
    expect("stale_inputs","stale plan",lambda:Publisher(root,names,"changed-manifest"))
    filename=pub.src/("Step"+first+".antt")
    raw=filename.read_bytes()
    atomic(filename,b"changed")
    expect("changed_step_before_normalization","Step data not visible/intact",lambda:mock_normalizer(pub,first,row))
    expect("changed_module_on_resume","changed module",lambda:Publisher(root,names,MANIFEST_SHA))
    atomic(filename,raw)
    with pub.index.open("ab") as f:
        f.write(b"unexpected\n")
    expect("torn_index_checkpoint","torn index/checkpoint",lambda:Publisher(root,names,MANIFEST_SHA))
    return outcome

def main(manifest, history):
    require(digest(manifest)==MANIFEST_SHA, "wrong immutable input manifest")
    history_prefix=b"".join(history.splitlines(keepends=True)[:126])
    require(digest(history_prefix)==HISTORY_SHA, "wrong immutable history")
    actual=json.loads(manifest)
    rows={k:v for k,v in actual.items() if re.fullmatch(r"Syntax[0-9]+_[a-z]+\.list",k)}
    names=sorted(k[:-5] for k in rows)
    require(len(names)==63 and all(v["type"]=="file" and v["mode"]==0o644 for v in rows.values()),"wrong syntax identities")
    with tempfile.TemporaryDirectory(prefix="ordinary-module-publisher-") as tmp:
        root=Path(tmp)
        scenarios=((1,False,False),(2,True,False),(1,False,True),(2,True,True))
        pairs=[trial(root/("trial"+str(i)),names,rows,*scenario) for i,scenario in enumerate(scenarios)]
        rejected=negatives(root/"negative",names,rows)
    generated=pairs[0][1]
    require(all(index==generated for _,index in pairs),"nondeterministic prototype")
    require(all(r["module_content_digests"]==pairs[0][0]["module_content_digests"] for r,_ in pairs),"synthetic output bytes differ")
    old=history_prefix.splitlines(keepends=True); new=generated.splitlines(keepends=True)
    differing=[i+1 for i,(a,b) in enumerate(zip(old,new)) if a!=b]
    # Acceptance comparison uses complete, unmodified byte arrays.
    exact=(generated==history_prefix)
    print(json.dumps({"prototype_only":True,"actual_compiler_or_antt_run":False,"manifest_sha":digest(manifest),
          "source_list_metadata":rows,"trials":[r for r,_ in pairs],"negative_tests":rejected,
          "planned_index":generated.decode("ascii"),"historical_prefix_sha":digest(history_prefix),
          "same_raw_line_multiset_diagnostic":sorted(old)==sorted(new),
          "exact_historical_comparator_passed":exact,"mismatched_positions":len(differing),
          "first_differing_line":differing[0] if differing else None,
          "historical_first_difference":old[differing[0]-1].decode("ascii") if differing else None,
          "generated_first_difference":new[differing[0]-1].decode("ascii") if differing else None,
          "real_fixture_allowed_by_gate":exact}, ensure_ascii=True, sort_keys=True, separators=(",",":")))

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--receipt",type=Path)
    parser.add_argument("--historical",type=Path)
    parser.add_argument("--manifest-deflate-base64")
    parser.add_argument("--history-base64")
    args=parser.parse_args()
    if args.receipt and args.historical:
        require(digest(args.receipt.read_bytes())==RECEIPT_SHA,"wrong original receipt")
        with zipfile.ZipFile(args.receipt) as archive:
            manifest=archive.read("r1/syntax-paths.json")
        history=args.historical.read_bytes()
    else:
        manifest=zlib.decompress(base64.b64decode(args.manifest_deflate_base64,validate=True),-15)
        history=base64.b64decode(args.history_base64,validate=True)
    main(manifest,history)
