"""K36: admit the independently compiled scalar-data callee variant, then lower actual typed MIR."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
from zipfile import ZipFile

R = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rattle_k34_lowering", R.parent / "k34" / "lower.py")
k34 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(k34)

CALLER = "1549270813374433682"
CALLEE = "15483147634422997013"
OPTION = "17723169604853152851"
MOMENT_ZIP = "c78f6a31a163bea292e6c1d7c3c4a5da861ee7d054457096e525af4519558999"
PACKET_ZIP = "ce0d5810c04d5fa05a5e8132fb9854d2507402d25463f176639559c171729ef3"
PREFIX = {"original": "variants", "changed": "mismatch-callee"}

def sha(b):
    return hashlib.sha256(b).hexdigest()

def need(ok, why):
    if not ok:
        raise ValueError(why)

def rows(data):
    return [json.loads(line) for line in data.splitlines()]

def pure_leaf(raw):
    """A precise closed three-operation proof obligation, not an analysis for arbitrary functions."""
    p = rows(raw)
    h = {
      "kind": "source-only", "name": "variants::change", "item": CALLEE,
      "variables": 9, "terms": 2, "result": "unit", "target_authorized": False,
    }
    need(len(p) == 17 and p[0] == h, "not the fixed typed scalar-data leaf")
    need(p[1:4] == [
      {"formal": "nonnull"}, {"term":{"type":"u8"}}, {"term":{"named":OPTION, "args":[0]}}
    ], "different formal or nominal Option<u8>")
    need(all(set(x)=={"local"} for x in p[4:13]), "not a local metadata prefix")
    need(p[-1] == {"complete":3}, "not three complete typed operations")
    ops = p[13:-1]
    arg = ops[0].get("value", {}).get("args", [])
    need(isinstance(arg,list) and len(arg)==1 and set(arg[0])=={"const"}, "leaf must construct a scalar literal")
    literal = arg[0]["const"].get("bits")
    need(type(literal) is int and 0 <= literal <= 255, "not a u8 literal")
    need(ops == [
        {"op":"assign", "dst":1, "value":{"op":"construct","variant":1,"type":{"term":1},"args":[{"const":{"type":"u8","bits":literal}}]}},
        {"op":"store","place":{"local":0,"type":{"term":1},"project":[]},"value":{"copy":1}},
        {"op":"return","value":{"const":{"type":"unit","bits":0}}},
    ], "leaf would do more than write the local scalar Option then return unit")
    # This form has no branching, call, reference formation or secret output.
    normalized=copy.deepcopy(p)
    normalized[13]["value"]["args"][0]["const"]["bits"]=0
    return literal, normalized

def compare_entities(base_caller, candidate_caller, base_leaf, candidate_leaf):
    need(candidate_caller == base_caller, "unproved changed caller")
    h=rows(candidate_caller)[0]
    need(h["item"] == CALLER and h["target_authorized"] is False, "not original caller source inventory")
    before, base_shape = pure_leaf(base_leaf)
    after, proposed_shape = pure_leaf(candidate_leaf)
    need(proposed_shape == base_shape, "leaf changes nonliteral data or behavior")
    return before, after

def must_refuse(check, message):
    try:
        check()
    except ValueError as err:
        need(message in str(err), str(err))
        return str(err)
    raise RuntimeError("admitted a scope-invalid control")

def main(out):
    out.mkdir(parents=True, exist_ok=False)
    known_geometry_bound, known = k34.inputs()  # independent K31 original caller and K32 target geometry
    moments = k34.read(R.parent / "archive/k31/moment-receipt.zip.b64", MOMENT_ZIP)
    inventory = k34.read(R.parent / "archive/k33/packed-inventory.zip.b64", PACKET_ZIP)
    a_source=moments.read("original-variants.rt")
    b_source=moments.read("mismatch-callee.rt")
    a_mir=moments.read("variants.mir")
    b_mir=moments.read("mismatch-callee.mir")
    needle=b"    *byte = Some(1);\n"
    need(a_source.count(needle)==1 and b_source == a_source.replace(needle, b"    *byte = Some(2);\n"), "not the independently compiled source control")
    meta=json.loads(inventory.read("summary.json"))
    for name, body in (("variants",a_mir),("mismatch-callee",b_mir)):
        need(meta["inputs"][name] == sha(body), "raw MIR not bound to recorded packet producer: "+name)
    need(len(a_mir) == len(b_mir) and [(a,b) for a,b in zip(a_mir[:-8],b_mir[:-8]) if a!=b] == [(1,2)],
         "not only the payload byte in the nontrailer MIR bytes")
    p,q=inventory.read("variants-lent.jsonl"),inventory.read("variants-change.jsonl")
    need({"lent":sha(p),"change":sha(q)}==known, "original packets not K34 binding")
    changed_lent=inventory.read("mismatch-callee-lent.jsonl")
    changed_leaf=inventory.read("mismatch-callee-change.jsonl")
    prior, changed=compare_entities(p,changed_lent,q,changed_leaf)
    need((prior,changed)==(1,2), "unexpected second genuine compiler output")
    real_control=inventory.read("mismatch-caller-lent.jsonl")
    control=must_refuse(lambda: compare_entities(p,real_control,q,q),"unproved changed caller")
    bad=rows(changed_leaf);bad[14]["place"]["local"]=1
    forged=json.dumps(bad[0]).encode()+b"\n"+b"\n".join(json.dumps(x).encode() for x in bad[1:])
    control2=must_refuse(lambda: compare_entities(p,changed_lent,q,forged),"more than write the local")
    controls={"genuine_two_call_caller":control,"synthetic_wrong_place_for_refusal_only":control2}
    (out/"refusals.json").write_text(json.dumps(controls,indent=2)+"\n")
    for tag, source, mir, pair, payload in (
      ("original",a_source,a_mir,(p,q),prior),
      ("changed",b_source,b_mir,(changed_lent,changed_leaf),changed),
    ):
      prefix=PREFIX[tag]
      caller, leaf=pair
      binding={"lent":sha(caller), "change":sha(leaf)}
      # Reuse the same typed lowering, not the original Wasm binary or an edited .wat template.
      wt=k34.compile_case(inventory,binding,prefix)
      for suffix,data in (("rt",source),("mir",mir),("lent.jsonl",caller),("change.jsonl",leaf),("wat",wt.encode())):
          (out/(tag+"."+suffix)).write_bytes(data)
      receipt = {"source":sha(source),"packed_mir":sha(mir),"packets":binding,
                 "payload":payload,"encoded_result":payload+1,"scope":"two pinned source artifacts only"}
      (out/(tag+".json")).write_text(json.dumps(receipt,indent=2)+"\n")
    (out/"refused-caller.jsonl").write_bytes(real_control)
    print(json.dumps({"exact_original_payload":prior,"independent_changed_payload":changed,"controls":controls}))

if __name__=="__main__":
    main(Path(sys.argv[1]))
