"""Identify which addition operand is waiting at the observed stack watermark.

Observation only. Reuse the original source, baseline, assertions, prior census,
and raw I/O capture. Fixed-size diagnostic storage; never called by default.
"""
import json
import sys
from pathlib import Path
import capture
import heap_nested_execute as previous

original_overlay = previous.profile_overlay

def overlay():
    original_overlay()
    source = previous.SRC
    m, n = previous.MACHINE, previous.NATIVE
    def edit(path, old, new):
        capture.rewrite(source, path, old, new)

    # A lane records the real argument position, kind, Cases node (if an Elim),
    # and the kind of the already-normalized first argument (not its value).
    # A dropped grouping invalidates the diagnostic rather than merging counts.
    edit(m, "struct NestedCensus {", """#[derive(Clone, Copy)]
struct OperandLane {
    key: [usize; 4], live: usize,
}
impl OperandLane { const EMPTY: Self = Self { key: [0; 4], live: 0 }; }
struct NestedCensus {
    operand: [OperandLane; 32],
    operand_admit: [OperandLane; 32],
    operand_refuse: [OperandLane; 32],
    operand_dropped: usize,""")
    edit(m, "live: [0, 0, 0, 63], spans:", """operand: [OperandLane::EMPTY; 32],
            operand_admit: [OperandLane::EMPTY; 32], operand_refuse: [OperandLane::EMPTY; 32],
            operand_dropped: 0,
            live: [0, 0, 0, 63], spans:""")
    edit(m, "if rejected { self.refused = peak } else { self.admitted = peak }",
        "if rejected { self.refused = peak; self.operand_refuse = self.operand } else { self.admitted = peak; self.operand_admit = self.operand }")
    edit(m, "        for (which, p) in [(\"admitted\", self.admitted), (\"refused\", self.refused)] {",
        """        for (which, p) in [("admitted", self.admitted), ("refused", self.refused)] {
            let lanes = if which == "admitted" { &self.operand_admit } else { &self.operand_refuse };
            eprintln!("operand_peak which={} at={} drops={} native_add={}", which, p.at, self.operand_dropped, p.op_counts[1]);
            for lane in lanes.iter().filter(|l| l.live != 0) {
                let [arg, kind, cases, prior] = lane.key;
                eprintln!("operand_lane which={} arg={} kind={} cases={} prior={} live={}", which,arg,kind,cases,prior,lane.live);
            }""")
    edit(m, "    pub(crate) fn profile_nested_op(&mut self, op: u8, enter: bool) {",
        """    pub(crate) fn profile_operand_enter(&mut self, arg: usize, v: Val, prior: Val) -> usize {
        let k = self.kind_of(v);
        // Do not force, read a definition, or consult a cache for a diagnostic.
        let mut cases_id = 0;
        if k == Some(Kind::Elim) && self.header(v).len() >= 2 {
            let cases = self.part(v, 1);
            if self.kind_of(cases) == Some(Kind::Cases) { cases_id = 1 + self.aux(cases) as usize; }
        }
        // prior: 0 = no earlier argument, 1 = Nat zero, 2 = other immediate Nat,
        // 3 = literal represented on the heap, 4 = other (do not assume impossible).
        let prior = if arg == 0 { 0 } else if let Some(n) = prior.as_nat() {
            if n == 0 { 1 } else { 2 }
        } else if prior.tag() == Tag::Lit { 3 } else { 4 };
        let key = [arg, k.map_or(63, |k| k as usize), cases_id, prior];
        let lanes = &mut self.profile_nested.operand;
        let slot = lanes.iter().position(|l| l.live != 0 && l.key == key)
            .or_else(|| lanes.iter().position(|l| l.live == 0));
        match slot {
            Some(i) => { lanes[i].key = key; lanes[i].live += 1; i }
            None => { self.profile_nested.operand_dropped += 1; 32 }
        }
    }
    pub(crate) fn profile_operand_exit(&mut self, slot: usize) {
        if slot < 32 { self.profile_nested.operand[slot].live -= 1; }
    }

    pub(crate) fn profile_nested_op(&mut self, op: u8, enter: bool) {""")
    edit(n, "&& let Some(it) = self.literal(takes(op)[known], parts.get(1 + known))",
        """&& let Some(it) = {
                let value = parts.get(1 + known);
                if op == ADD {
                    let slot = self.profile_operand_enter(known, value, literals[0]);
                    let answer = self.literal(takes(op)[known], value);
                    self.profile_operand_exit(slot);
                    answer
                } else {
                    self.literal(takes(op)[known], value)
                }
            }""")

def main():
    previous.profile_overlay = overlay
    status = previous.main()
    out = Path(sys.argv[1]).resolve()
    raw = (out / "profile" / "actual.log").read_text(errors="replace")
    reports = []
    current = {}
    import re
    for line in raw.splitlines():
        peak = re.search(r"operand_peak which=(admitted|refused) at=(\d+) drops=(\d+) native_add=(\d+)", line)
        if peak:
            lab = peak[1]
            if lab == "admitted":
                current = {}
                reports.append(current)
            assert lab not in current
            current[lab] = dict(at=int(peak[2]), drops=int(peak[3]), native_add=int(peak[4]), operands=[])
        lane = re.search(r"operand_lane which=(admitted|refused) arg=(\d+) kind=(\d+) cases=(\d+) prior=(\d+) live=(\d+)", line)
        if lane:
            arg, kind, case, prior, live = map(int, lane.groups()[1:])
            current[lane[1]]["operands"].append(dict(argument=arg, entry_kind=kind, cases=(case-1 if case else None), earlier_literal=prior, frames=live))
    original = json.loads((out / "allocation-records.json").read_text())
    assert len(reports) == len(original) != 0
    for rec, reference in zip(reports, original):
        for lab in ("admitted","refused"):
            q = rec[lab]
            assert q["at"] == reference["nested"][lab]["at"] and not q["drops"]
            pending = sum(a["frames"] for a in q["operands"])
            assert all(a["argument"] in (0,1) and a["frames"] > 0 for a in q["operands"])
            assert pending <= q["native_add"]
            q["additions_outside_operand"] = q["native_add"] - pending
    assert any(any(a["frames"] > 1 for a in rec["admitted"]["operands"]) for rec in reports)
    (out / "operand-records.json").write_text(json.dumps(reports, indent=2)+"\n", encoding="utf-8")
    files = sorted(p for p in out.rglob("*") if p.is_file() and p.name != "SHA256SUMS")
    (out / "SHA256SUMS").write_bytes("".join(f"{capture.digest(p)}  {p.relative_to(out).as_posix()}\n" for p in files).encode())
    print(json.dumps(reports), flush=True)
    return status

if __name__ == "__main__":
    raise SystemExit(main())
