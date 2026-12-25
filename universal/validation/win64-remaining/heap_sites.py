"""Observation-only strict-heap census on the unchanged original long-list fixture.

No cap, fixture, rule, allocator or memoization changes. The original capture
harness retains exact wire frames and native toolchain; counters reconcile
every committed word at the success/refusal boundary. A green diagnostic job
is NOT a passing Windows Judge corpus.
"""
from pathlib import Path
import hashlib
import json
import platform
import re
import subprocess
import sys
import capture

ROOT = capture.BASE
SRC = capture.SOURCE
CASE = "the_length_of_each_tail_of_a_long_list_is_found_once"
ARGS = capture.CARGO + [CASE, "--", "--exact", "--nocapture", "--test-threads=1"]
MACHINE = "kernels/judge/src/machine.rs"
VALUE = "kernels/judge/src/value.rs"

def profile_overlay():
    capture.overlay(SRC)
    capture.rewrite(SRC, MACHINE, "    top: usize,\n    stack: Room<'h>,", "    top: usize,\n    profile_words: [usize; 64],\n    profile_fresh: [usize; 64],\n    profile_first_hit: [usize; 64],\n    profile_table_hit: [usize; 64],\n    profile_raw: usize,\n    profile_zeros: usize,\n    stack: Room<'h>,")
    capture.rewrite(SRC, MACHINE, "            top: 0,\n            stack,", "            top: 0,\n            profile_words: [0; 64],\n            profile_fresh: [0; 64],\n            profile_first_hit: [0; 64],\n            profile_table_hit: [0; 64],\n            profile_raw: 0,\n            profile_zeros: 0,\n            stack,")
    capture.rewrite(SRC, MACHINE, "        (self.top, self.sp, self.cp) = (0, self.context, 0);", "        (self.top, self.sp, self.cp) = (0, self.context, 0);\n        self.profile_words.fill(0);\n        self.profile_fresh.fill(0);\n        self.profile_first_hit.fill(0);\n        self.profile_table_hit.fill(0);\n        self.profile_raw = 0;\n        self.profile_zeros = 0;")
    capture.rewrite(SRC, MACHINE, "        } else if let Some(known) = self.is(first.get(), BRIEF, h, header, parts) {\n            return new.moved_to(known);", "        } else if let Some(known) = self.is(first.get(), BRIEF, h, header, parts) {\n            self.profile_first_hit[header.kind() as usize] += 1;\n            return new.moved_to(known);")
    capture.rewrite(SRC, MACHINE, "                Ok(known) => return new.moved_to(known),", "                Ok(known) => {\n                    self.profile_table_hit[header.kind() as usize] += 1;\n                    return new.moved_to(known);\n                }")
    capture.rewrite(SRC, MACHINE, "        self.top = end;\n        new", "        self.profile_words[header.kind() as usize] += end - self.top;\n        self.profile_fresh[header.kind() as usize] += 1;\n        self.top = end;\n        new")
    capture.rewrite(SRC, MACHINE, "        self.top += N;\n        Run(&self.heap.all()[at..at + N])", "        self.profile_raw += N;\n        self.top += N;\n        Run(&self.heap.all()[at..at + N])")
    capture.rewrite(SRC, MACHINE, "        self.top += n;\n        Run(all)", "        self.profile_zeros += n;\n        self.top += n;\n        Run(all)")
    capture.rewrite(SRC, VALUE, "            const ALL: &[Kind]", "            pub(crate) const ALL: &[Kind]")
    capture.rewrite(SRC, MACHINE, "    pub(crate) fn trace_geometry(&self) {", "    pub(crate) fn trace_geometry(&self) {\n        let counted = self.profile_words.iter().sum::<usize>() + self.profile_raw + self.profile_zeros;\n        assert_eq!(counted, self.top, \"every committed heap word must be accounted for\");\n        eprintln!(\"heap_profile total={} raw={} zeros={} external_charged={} stack_high={} context={}\",\n            counted, self.profile_raw, self.profile_zeros, self.charged, self.high, self.context);\n        for &kind in Kind::ALL {\n            let k = kind as usize;\n            if self.profile_fresh[k] != 0 || self.profile_first_hit[k] != 0 || self.profile_table_hit[k] != 0 {\n                eprintln!(\"heap_profile_kind {:?} words={} fresh={} first_hits={} table_hits={}\",\n                    kind, self.profile_words[k], self.profile_fresh[k], self.profile_first_hit[k], self.profile_table_hit[k]);\n            }\n        }")

    capture.rewrite(SRC, MACHINE, "    profile_zeros: usize,\n    stack: Room<'h>,", "    profile_zeros: usize,\n    profile_sites: std::collections::BTreeMap<(&'static str, u32, u32, usize), (usize, usize)>,\n    profile_site_omitted: usize,\n    stack: Room<'h>,")
    capture.rewrite(SRC, MACHINE, "            profile_zeros: 0,\n            stack,", "            profile_zeros: 0,\n            profile_sites: std::collections::BTreeMap::new(),\n            profile_site_omitted: 0,\n            stack,")
    capture.rewrite(SRC, MACHINE, "        self.profile_zeros = 0;", "        self.profile_zeros = 0;\n        self.profile_sites.clear();\n        self.profile_site_omitted = 0;")
    capture.rewrite(SRC, MACHINE, "        self.profile_words[header.kind() as usize] += end - self.top;", "        if matches!(header.kind(), Kind::Elim | Kind::Con | Kind::Op | Kind::Memo) {\n            let loc = std::panic::Location::caller();\n            let key = (loc.file(), loc.line(), loc.column(), header.kind() as usize);\n            if self.profile_sites.len() < 256 || self.profile_sites.contains_key(&key) {\n                let counts = self.profile_sites.entry(key).or_default();\n                counts.0 += end - self.top;\n                counts.1 += 1;\n            } else {\n                self.profile_site_omitted += end - self.top;\n            }\n        }\n        self.profile_words[header.kind() as usize] += end - self.top;")
    capture.rewrite(SRC, MACHINE, "        for &kind in Kind::ALL {", "        let selected = [Kind::Elim, Kind::Con, Kind::Op, Kind::Memo];\n        let selected_words = selected.into_iter().map(|kind| self.profile_words[kind as usize]).sum::<usize>();\n        let site_words = self.profile_sites.values().map(|it| it.0).sum::<usize>();\n        assert_eq!(site_words + self.profile_site_omitted, selected_words);\n        eprintln!(\"heap_profile_sites selected={} counted={} omitted={}\", selected_words, site_words, self.profile_site_omitted);\n        for (&(file, line, column, kind), &(words, fresh)) in &self.profile_sites {\n            eprintln!(\"heap_profile_site {:?} file={} line={} column={} words={} fresh={}\", Kind::ALL[kind], file, line, column, words, fresh);\n        }\n        for &kind in Kind::ALL {")
    capture.rewrite(SRC, MACHINE, "    pub fn mk(&mut self,", "    #[track_caller]\n    pub fn mk(&mut self,")
    capture.rewrite(SRC, MACHINE, "    pub fn mk_frame(", "    #[track_caller]\n    pub fn mk_frame(")
    capture.rewrite(SRC, MACHINE, "    pub(crate) fn make(", "    #[track_caller]\n    pub(crate) fn make(")
    capture.rewrite(SRC, MACHINE, "    pub(crate) fn make_of(", "    #[track_caller]\n    pub(crate) fn make_of(")
    capture.rewrite(SRC, MACHINE, "    pub(crate) fn make_after(", "    #[track_caller]\n    pub(crate) fn make_after(")
    capture.rewrite(SRC, MACHINE, "    fn commit(", "    #[track_caller]\n    fn commit(")

def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=False)
    oracle = SRC / "kernels/judge/tests/runs.rs"
    digest = capture.digest(oracle)
    if digest != "70c1e1af0a2a3e089c54ad214e3f9d6cf2c46bcdd05117dd8c87325fe6cf8462":
        raise RuntimeError("original unchanged assertions digest changed")
    (out / "assertions.rs").write_bytes(oracle.read_bytes())
    report = {"revision": subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip(),
              "host": platform.platform(), "assertions_sha256": digest,
              "scope": "allocation site counters only for Elim/Con/Op/Memo, no strict-corpus completion claim"}
    report["toolchain_exit"] = capture.command(["rustc","-vV"], SRC, out/"rustc.txt")
    report["baseline_exit"] = capture.command(ARGS, SRC, out/"baseline.log")
    if subprocess.check_output(["git","status","--porcelain","--","antt/kernels/judge"], cwd=ROOT).strip():
        raise RuntimeError("dirty Judge sources")
    profile_overlay()
    if capture.digest(oracle) != digest:
        raise RuntimeError("assertions were modified")
    capture.command(["git","diff","--no-color","--","antt/kernels/judge"], ROOT, out/"observation-only.patch")
    case = out / "profile"
    case.mkdir()
    report["profile_exit"] = capture.command(ARGS, SRC, case/"actual.log", {"RATTLE_EVIDENCE":str(case)})
    log = (case/"actual.log").read_text(encoding="utf-8",errors="replace")
    baseline = (out/"baseline.log").read_text(encoding="utf-8",errors="replace")
    frames = sorted(case.glob("session-*/*.in"))
    report["frames"] = len(frames)
    report["complete_io"] = bool(frames) and all(p.with_suffix(".out").is_file() and p.with_suffix(".open").is_file() for p in frames)
    records = []
    current = None
    for line in log.splitlines():
        m = re.search(r"heap_profile total=(\d+) raw=(\d+) zeros=(\d+) external_charged=(\d+) stack_high=(\d+) context=(\d+)", line)
        if m:
            current = dict(zip(("total","raw","zeros","external_charged","stack_high","context"), map(int, m.groups())))
            current["kinds"] = []
            current["sites"] = []
            records.append(current)
        m = re.search(r"heap_profile_kind (\w+) words=(\d+) fresh=(\d+) first_hits=(\d+) table_hits=(\d+)", line)
        if m and current is not None:
            current["kinds"].append(dict(zip(("kind","words","fresh","first_hits","table_hits"),[m[1],*map(int,m.groups()[1:])])))
        m = re.search(r"heap_profile_sites selected=(\d+) counted=(\d+) omitted=(\d+)", line)
        if m and current is not None:
            current["site_totals"] = dict(zip(("selected","counted","omitted"),map(int,m.groups())))
        m = re.search(r"heap_profile_site (\w+) file=(.+?) line=(\d+) column=(\d+) words=(\d+) fresh=(\d+)",line)
        if m and current is not None:
            current["sites"].append(dict(zip(("kind","file","line","column","words","fresh"),[m[1],m[2],*map(int,m.groups()[2:])])))
    report["profile_records"] = len(records)
    reconciled = bool(records) and all(r["total"] == r["raw"]+r["zeros"]+sum(k["words"] for k in r["kinds"]) for r in records)
    site_reconciled = bool(records) and all(
        "site_totals" in r and r["site_totals"]["omitted"] == 0 and
        r["site_totals"]["selected"] == r["site_totals"]["counted"] ==
        sum(s["words"] for s in r["sites"]) and
        all(sum(s["words"] for s in r["sites"] if s["kind"] == k["kind"]) == k["words"]
            and sum(s["fresh"] for s in r["sites"] if s["kind"] == k["kind"]) == k["fresh"]
            for k in r["kinds"] if k["kind"] in ("Elim","Con","Op","Memo"))
        for r in records)
    report["all_reconciled"] = reconciled
    report["all_selected_sites_reconciled"] = site_reconciled
    (out/"allocation-records.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
    windows = platform.system() == "Windows"
    # Accept exactly the known success/failure boundary, not arbitrary process failure.
    if windows:
        matching = report["baseline_exit"] != 0 and report["profile_exit"] != 0 and all("assertion `left == right` failed: yes: Some(\"Tails.\")" in s and "left: 3" in s and "right: 0" in s for s in (baseline,log)) and "task resource=Some(Memory)" in log and any(8_300_000 <= int(m) <= 8_388_608 for m in re.findall(r"geometry heap=(\d+)/8388608",log))
        # A candidate may genuinely solve the case; require all three original
        # input sessions and unchanged assertions instead of requiring refusal.
        if report["baseline_exit"] == 0 and report["profile_exit"] == 0:
            matching = len(frames) == 93 and all("1 passed; 0 failed" in s for s in (baseline,log))
    else:
        matching = report["baseline_exit"] == 0 and report["profile_exit"] == 0 and all("1 passed; 0 failed" in s for s in (baseline,log))
    report["consistent_unchanged_fixture_outcome"] = matching
    (out/"summary.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    files = sorted(p for p in out.rglob("*") if p.is_file())
    (out/"SHA256SUMS").write_bytes("".join(f"{capture.digest(p)}  {p.relative_to(out).as_posix()}\n" for p in files).encode())
    print(json.dumps(report,indent=2),flush=True)
    return int(not (report["toolchain_exit"] == 0 and matching and reconciled and site_reconciled and report["complete_io"]))

if __name__ == "__main__":
    raise SystemExit(main())
