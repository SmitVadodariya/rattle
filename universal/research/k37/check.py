"""K37 gate for exactly two sequential unique loans into one rooted Option<u8> cell.
Only actual compiler receipts may enter the positive gate; local synthetic fixtures test rejection.
No target borrow or compiler correctness theorem is asserted.
"""
import json,sys,copy
from pathlib import Path

CALLER="1549270813374433682"
CALLEE="15483147634422997013"
OPTION="17723169604853152851"
# Independently observed in the previously refused authentic two-call trace.
CALLS=((5,3,4,"root/0/2"),(8,5,6,"root/0/4"))

def need(ok,why):
    if not ok: raise ValueError(why)

def gate(rows):
    def kind(k): return [x for x in rows if x.get("kind")==k]
    need(not kind("same-admission-refused") and not kind("emitter-refused"),"incomplete original compiler observation")
    bindings=kind("checked-packed-binding")
    need(len(bindings)==2 and {(x["role"],x["id"],x["exact_bytes"]) for x in bindings}==
         {("caller",CALLER,True),("callee",CALLEE,True)},"source-body/packed binding")
    formal=kind("source-formal")
    need(len(formal)==1 and
         (formal[0]["id"],formal[0]["mode"],formal[0]["referent"],formal[0]["argument"],formal[0]["result"])
         ==(CALLEE,"unique",OPTION,"u8","unit"),"unique nominal source formal")
    packed=kind("packed-call")
    need(len(packed)==2 and [tuple(x[k] for k in ("argument","destination","path")) for x in packed]
         ==[x[1:] for x in CALLS] and all(x["callee"]==CALLEE for x in packed),"two genuine packed calls")
    closure=kind("packed-closure")
    need(closure==[{"kind":"packed-closure","caller":CALLER,"calls":2}],"closed packed call count")
    emitted=kind("emitted-at-point")
    need(len(emitted)==2 and [tuple(x[k] for k in ("point","argument","destination")) for x in emitted]
         ==[x[:3] for x in CALLS],"same-phase point mapping")
    for x in emitted:
        need(x["callee"]==CALLEE and x["argument"]==x["packed_argument"] and x["destination"]==x["packed_destination"],"unbound packed operand")
    same=kind("same-admission")
    need(len(same)==2 and [tuple(x[k] for k in ("point","argument","destination")) for x in same]
         ==[x[:3] for x in CALLS],"two source admissions")
    need(len({x["root"] for x in same})==1 and len({x["loan"] for x in same})==2
         and all(x["caller"]==CALLER and x["same_compiler_body"] is True and x["official_solution"] is True for x in same),
         "two fresh loans to same mutable root")
    need(same[0]["loan_point"]<same[0]["point"]<same[1]["loan_point"]<same[1]["point"],"sequential source points")
    domains=kind("moment-domain")
    need(len(domains)==2 and len({x["loan"] for x in domains})==2,"two complete moment domains")
    need(len({tuple(x[k] for k in ("points","variables","main_end","cancel_start")) for x in domains})==1,"different source domain")
    n=domains[0]["points"]
    need(type(n) is int and 0<n<=128 and 0<domains[0]["main_end"]<=domains[0]["cancel_start"]<=n,"invalid source domain")
    moments=kind("loan-moment")
    need(len(moments)==6*n and {x["loan"] for x in moments}=={x["loan"] for x in same},"incomplete two-loan coverage")
    maps=[]
    for a in same:
        q=[x for x in moments if x["loan"]==a["loan"]]
        d=next(x for x in domains if x["loan"]==a["loan"])
        need(d["call_point"]==a["point"] and len(q)==3*n and {(x["p"],x["phase"]) for x in q}=={(i,t) for i in range(n) for t in range(3)},"missing exact source moments")
        m={(x["p"],x["phase"]):x for x in q}
        for x in q:
            need(type(x["live_holders"]) is int and 0<=x["live_holders"]<=1,"not a unique holder")
            need(x["hidden"] is False and x["given"] is False,"hidden/escaped loan")
            need(type(x["call_origin_has_atom"]) is bool and type(x["call_origin_live"]) is bool,"invalid origin values")
            k=(x["p"],x["phase"])
            # Every moment before loan creation and after its call is dead.
            if k<(a["loan_point"],2) or k>(a["point"],1):
                need(x["live_holders"]==0,"loan alive outside its admitted interval")
        for k in ((a["loan_point"],2),(a["point"],0),(a["point"],1)):
            need(m[k]["live_holders"]==1,"expected sole live holder missing")
        need(m[a["point"],1]["call_origin_has_atom"] is True,"official call atom absent")
        maps.append(m)
    kinds={p:maps[0][p,0]["statement"] for p in range(n)}
    need(all(m[p,t]["statement"]==kinds[p] for m in maps for p in range(n) for t in range(3)),"different source statement")
    need([p for p,k in kinds.items() if k=="call"]==[5,8] and list(kinds.values()).count("return")==1
         and not set(kinds.values()) & {"branch","switch","loop","await"},"not bounded straight-line caller")
    need(all(maps[0][i,t]["live_holders"]+maps[1][i,t]["live_holders"]<=1 for i in range(n) for t in range(3)),"overlapping source leases")
    return {"claims":"exact two-call source lifetime and emitted/packed binding only",
            "caller":CALLER,"callee":CALLEE,"points":n,"moments":6*n,
            "loans":[{"loan":a["loan"],"start":a["loan_point"],"call":a["point"],
                      "live":[[i,t] for i,t in sorted(m) if m[i,t]["live_holders"]]} for a,m in zip(same,maps)],
            "no_overlap":True,"target_borrow_authorized":False}

def negatives(rows):
    for tag in ("missing","overlap","hidden","wrong-packet","wrong-bound"):
        a=copy.deepcopy(rows)
        if tag=="missing": a.remove(next(x for x in a if x["kind"]=="loan-moment"))
        elif tag=="overlap":
            aa=[x for x in a if x["kind"]=="same-admission"]
            q=next(x for x in a if x["kind"]=="loan-moment" and x["loan"]==aa[0]["loan"] and x["p"]==aa[1]["point"] and x["phase"]==1)
            q["live_holders"]=1
        elif tag=="hidden": next(x for x in a if x["kind"]=="loan-moment")["hidden"]=True
        elif tag=="wrong-packet": next(x for x in a if x["kind"]=="packed-call")["destination"]=999
        else: next(x for x in a if x["kind"]=="checked-packed-binding")["exact_bytes"]=False
        try: gate(a)
        except ValueError: pass
        else: raise RuntimeError("control not refused: "+tag)
    return 5

if __name__=="__main__":
    rows=[json.loads(s) for s in Path(sys.argv[1]).read_text().splitlines()]
    result=gate(rows)
    result["rejected_receipt_mutations"]=negatives(rows)
    print(json.dumps(result,indent=2))
