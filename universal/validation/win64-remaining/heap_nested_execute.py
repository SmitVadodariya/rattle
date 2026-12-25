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
NATIVE = "kernels/judge/src/native.rs"
RUN = "kernels/judge/src/run.rs"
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

    # Independent actual lowered-HYP allocation and sampled active-run spine census.
    capture.rewrite(SRC, MACHINE, "    profile_site_omitted: usize,\n    stack: Room<'h>,", "    profile_site_omitted: usize,\n    profile_hyp: std::collections::BTreeMap<(u32, u32, u8, u8, bool, bool), (usize, usize, usize, usize)>,\n    profile_hyp_omitted: usize,\n    profile_stack_next: usize,\n    profile_stack_samples: Vec<(usize, usize, [usize; 4], usize, bool)>,\n    stack: Room<'h>,")
    capture.rewrite(SRC, MACHINE, "            profile_site_omitted: 0,\n            stack,", "            profile_site_omitted: 0,\n            profile_hyp: std::collections::BTreeMap::new(),\n            profile_hyp_omitted: 0,\n            profile_stack_next: 0,\n            profile_stack_samples: Vec::new(),\n            stack,")
    capture.rewrite(SRC, MACHINE, "        self.profile_site_omitted = 0;", "        self.profile_site_omitted = 0;\n        self.profile_hyp.clear();\n        self.profile_hyp_omitted = 0;\n        self.profile_stack_next = 0;\n        self.profile_stack_samples.clear();")
    capture.rewrite(SRC, MACHINE, "    pub(crate) fn trace_geometry(&self) {", "    pub(crate) fn profile_hyp_begin(&mut self, key: (u32, u32, u8, u8, bool, bool)) -> usize {\n        if self.profile_hyp.len() < 256 || self.profile_hyp.contains_key(&key) {\n            self.profile_hyp.entry(key).or_default().0 += 1;\n        } else {\n            self.profile_hyp_omitted += 1;\n        }\n        self.top\n    }\n\n    pub(crate) fn profile_hyp_end(&mut self, key: (u32, u32, u8, u8, bool, bool), before: usize) {\n        if let Some(counts) = self.profile_hyp.get_mut(&key) {\n            let words = self.top - before;\n            counts.1 += 1;\n            counts.2 += usize::from(words != 0);\n            counts.3 += words;\n        }\n    }\n\n    pub(crate) fn profile_stack_due(&mut self, at: usize) -> bool {\n        let above = at.saturating_sub(self.context);\n        if above < self.profile_stack_next {\n            return false;\n        }\n        self.profile_stack_next = (above / 65536 + 1) * 65536;\n        true\n    }\n\n    pub(crate) fn profile_stack_sample(&mut self, at: usize, base: usize, counts: [usize; 4], compact: usize, valid: bool) {\n        assert!(self.profile_stack_samples.len() < 2048, \"bounded observation-only spine storage\");\n        self.profile_stack_samples.push((at, base, counts, compact, valid));\n    }\n\n    pub(crate) fn trace_geometry(&self) {")
    capture.rewrite(SRC, MACHINE, "        for &kind in Kind::ALL {", "        let hyp_words = self.profile_hyp.values().map(|x| x.3).sum::<usize>();\n        let hyp_fresh = self.profile_hyp.values().map(|x| x.2).sum::<usize>();\n        let hyp_attempts = self.profile_hyp.values().map(|x| x.0).sum::<usize>();\n        let hyp_completed = self.profile_hyp.values().map(|x| x.1).sum::<usize>();\n        eprintln!(\"heap_profile_hyp_totals words={} fresh={} attempts={} completed={} omitted={}\", hyp_words, hyp_fresh, hyp_attempts, hyp_completed, self.profile_hyp_omitted);\n        for (&(cases, sort, case_tag, on_tag, case_closed, on_closed), &(attempted, completed, fresh, words)) in &self.profile_hyp {\n            eprintln!(\"heap_profile_hyp cases={} sort={} case_tag={} on_tag={} case_closed={} on_closed={} attempts={} completed={} fresh={} words={}\", cases, sort, case_tag, on_tag, u8::from(case_closed), u8::from(on_closed), attempted, completed, fresh, words);\n        }\n        for &(at, base, counts, compact, valid) in &self.profile_stack_samples {\n            eprintln!(\"heap_profile_stack at={} base={} return={} memo={} update={} base_count={} compact={} valid={}\", at, base, counts[0], counts[1], counts[2], counts[3], compact, u8::from(valid));\n        }\n        for &kind in Kind::ALL {")
    capture.rewrite(SRC, RUN, "        let v = self.mk_frame(Kind::Elim, (self.w(pc, 1) >> 32) as u32, on, [cases]);\n        self.put(v, pc, 2, fp)", "        let sort = (self.w(pc, 1) >> 32) as u32;\n        let cases_id = if cases.tag() >= Tag::Lit && cases.as_unmade().is_none() {\n            self.aux(cases)\n        } else {\n            u32::MAX\n        };\n        let key = (cases_id, sort, cases.tag() as u8, on.tag() as u8, cases.flags() == 0, on.flags() == 0);\n        let before = self.profile_hyp_begin(key);\n        let v = self.mk_frame(Kind::Elim, sort, on, [cases]);\n        self.profile_hyp_end(key, before);\n        self.put(v, pc, 2, fp)")
    capture.rewrite(SRC, RUN, "        self.r.wp = at;\n        self.frame_room(at);", "        self.r.wp = at;\n        // Read the actual live linked run-record spine at bounded increasing\n        // stack offsets. The root of an inner execute() is its own BASE, not\n        // the hidden outer Rust call stack. No depth-derived extrapolation.\n        if self.profile_stack_due(at) {\n            let mut cursor = at;\n            let mut counts = [0usize; 4];\n            let mut eligible = 0usize;\n            let valid = loop {\n                let tag = self.slot(cursor).get() & 3;\n                counts[tag as usize] += 1;\n                if tag == BASE {\n                    break true;\n                }\n                if tag == UPDATE {\n                    let v = Val(self.slot(cursor + 3).get());\n                    if matches!(v.tag(), Tag::Call | Tag::Flex)\n                        && v.flags() == 0 && v.0 & 3 == 0\n                        && v.as_unmade().is_none()\n                    {\n                        eligible += 1;\n                    }\n                }\n                let below = self.slot(cursor + 1).get() as u32 as usize;\n                if below >= cursor {\n                    break false;\n                }\n                cursor = below;\n            };\n            self.profile_stack_sample(at, cursor, counts, eligible, valid);\n        }\n        self.frame_room(at);")

    # Actual unary typed fold admission and charged memo creation counts.
    capture.rewrite(SRC, MACHINE, "    profile_hyp_omitted: usize,\n    profile_stack_next: usize,", "    profile_hyp_omitted: usize,\n    profile_unary_nat: [u64; 8],\n    profile_stack_next: usize,")
    capture.rewrite(SRC, MACHINE, "            profile_hyp_omitted: 0,\n            profile_stack_next: 0,", "            profile_hyp_omitted: 0,\n            profile_unary_nat: [0; 8],\n            profile_stack_next: 0,")
    capture.rewrite(SRC, MACHINE, "        self.profile_hyp_omitted = 0;\n        self.profile_stack_next = 0;", "        self.profile_hyp_omitted = 0;\n        self.profile_unary_nat = [0; 8];\n        self.profile_stack_next = 0;")
    capture.rewrite(SRC, MACHINE, "    pub(crate) fn trace_geometry(&self) {", "    pub(crate) fn profile_unary_nat_count(&mut self, k: usize, by: u64) {\n        self.profile_unary_nat[k] += by;\n    }\n\n    pub(crate) fn trace_geometry(&self) {")
    capture.rewrite(SRC, MACHINE, "        for &kind in Kind::ALL {", "        let (rows, capacity, taken) = self.unary_anchors.as_ref().map_or((0,0,0), |it| (it.rows.len(), it.rows.capacity(), it.taken));\n        eprintln!(\"heap_profile_unary_nat attempts={} reads_missing={} shape_admitted={} completed={} anchor_stored={} anchor_requests={} anchor_lookups={} anchor_hits={}\",\n            self.profile_unary_nat[0], self.profile_unary_nat[1], self.profile_unary_nat[2], self.profile_unary_nat[3], self.profile_unary_nat[4], self.profile_unary_nat[5], self.profile_unary_nat[6], self.profile_unary_nat[7]);\n        eprintln!(\"heap_profile_unary_cache rows={} capacity={} taken={} reserved={}\", rows, capacity, taken, self.unary_anchor_reserved);\n        for &kind in Kind::ALL {")
    capture.rewrite(SRC, NATIVE, "        if !self.reads.has(Read::Text, owner.0) || !self.reads.has(Read::Text, nat.0) {\n            return None;\n        }", "        if !self.reads.has(Read::Text, owner.0) || !self.reads.has(Read::Text, nat.0) {\n            self.profile_unary_nat_count(1, 1);\n            return None;\n        }")
    capture.rewrite(SRC, NATIVE, "        let (zero, suc, many) = self.unary_nat_cases(cases)?;", "        self.profile_unary_nat_count(0, 1);\n        let (zero, suc, many) = self.unary_nat_cases(cases)?;\n        self.profile_unary_nat_count(2, 1);")
    capture.rewrite(SRC, NATIVE, "            if n % (many * 16) == 0 {\n                self.unary_anchor_put(cases, head, n);\n            }", "            if n % (many * 16) == 0 {\n                self.profile_unary_nat_count(5, 1);\n                if self.unary_anchor_put(cases, head, n) {\n                    self.profile_unary_nat_count(4, 1);\n                }\n            }")
    capture.rewrite(SRC, NATIVE, "        self.set_cell(v, answer);\n        Some(answer)\n    }\n\n    fn literal_head", "        self.set_cell(v, answer);\n        self.profile_unary_nat_count(3, 1);\n        Some(answer)\n    }\n\n    fn literal_head")

    capture.rewrite(SRC, MACHINE, "        let anchors = self.unary_anchors.as_ref()?;\n        Val(anchors.fixed_get([cases.0, head.0], &mut self.meter)).as_nat()", "        let result = match self.unary_anchors.as_ref() {\n            Some(anchors) => Val(anchors.fixed_get([cases.0, head.0], &mut self.meter)).as_nat(),\n            None => None,\n        };\n        self.profile_unary_nat_count(6, 1);\n        self.profile_unary_nat_count(7, u64::from(result.is_some()));\n        result")

    capture.rewrite(SRC, MACHINE, "pub struct Machine<'h> {", "// Observation-only counters. No storage grows with evaluated depth.\n// Heap/stack limits, values, return records and native semantics untouched.\n#[derive(Clone, Copy)]\nstruct NestPeak {\n    at: usize,\n    depth: usize,\n    root: usize,\n    base: usize,\n    kind: usize,\n    suspended: usize,\n    active: usize,\n    pre: usize,\n    ops: usize,\n    valid: usize,\n    spans: [usize; 64],\n    counts: [usize; 64],\n    op_counts: [usize; 32],\n}\nimpl NestPeak {\n    const EMPTY: Self = Self {\n        at: 0, depth: 0, root: 0, base: 0, kind: 63, suspended: 0, active: 0,\n        pre: 0, ops: 0, valid: 0, spans: [0; 64], counts: [0; 64], op_counts: [0; 32],\n    };\n}\nstruct NestedCensus {\n    // depth, root mark, active execute mark, active waiting kind\n    live: [usize; 4],\n    spans: [usize; 64],\n    counts: [usize; 64],\n    op_counts: [usize; 32],\n    bad: usize,\n    admitted: NestPeak,\n    refused: NestPeak,\n}\nimpl NestedCensus {\n    fn new() -> Self {\n        Self {\n            live: [0, 0, 0, 63], spans: [0; 64], counts: [0; 64], op_counts: [0; 32],\n            bad: 0, admitted: NestPeak::EMPTY, refused: NestPeak::EMPTY,\n        }\n    }\n    fn enter(&mut self, mark: usize, kind: usize) -> ([usize; 4], usize) {\n        let old @ [depth, root, base, prior_kind] = self.live;\n        let span = if depth == 0 { 0 } else {\n            if mark < base { self.bad += 1; }\n            let span = mark.saturating_sub(base);\n            self.spans[prior_kind] += span;\n            self.counts[prior_kind] += 1;\n            span\n        };\n        self.live = [depth + 1, if depth == 0 { mark } else { root }, mark, kind];\n        (old, span)\n    }\n    fn exit(&mut self, (old, span): ([usize; 4], usize)) {\n        let [depth, _, _, prior_kind] = old;\n        if depth != 0 {\n            self.spans[prior_kind] -= span;\n            self.counts[prior_kind] -= 1;\n        }\n        self.live = old;\n    }\n    fn snapshot(&mut self, at: usize, context: usize, rejected: bool) {\n        if at <= (if rejected { self.refused.at } else { self.admitted.at }) { return; }\n        let [depth, root, base, kind] = self.live;\n        let (root, base, kind) = if depth == 0 { (context, context, 63) } else { (root, base, kind) };\n        let suspended: usize = self.spans.iter().sum();\n        let count: usize = self.counts.iter().sum();\n        let active = at.saturating_sub(base);\n        let pre = root.saturating_sub(context);\n        let valid = usize::from(self.bad == 0 && context <= root && root <= base && base <= at\n            && suspended == base - root && count == depth.saturating_sub(1)\n            && context + pre + suspended + active == at);\n        let peak = NestPeak {\n            at, depth, root, base, kind, suspended, active, pre,\n            ops: self.op_counts.iter().sum(), valid,\n            spans: self.spans, counts: self.counts, op_counts: self.op_counts,\n        };\n        if rejected { self.refused = peak } else { self.admitted = peak }\n    }\n    fn report(&self) {\n        for (which, p) in [(\"admitted\", self.admitted), (\"refused\", self.refused)] {\n            eprintln!(\"heap_profile_nested which={} at={} depth={} root={} base={} kind={} suspended={} active={} pre={} ops={} valid={} bad={}\",\n                which,p.at,p.depth,p.root,p.base,p.kind,p.suspended,p.active,p.pre,p.ops,p.valid,self.bad);\n            for (k, (&words, &count)) in p.spans.iter().zip(p.counts.iter()).enumerate() {\n                if words != 0 || count != 0 {\n                    eprintln!(\"heap_profile_nested_kind which={} kind={} words={} frames={}\", which,k,words,count);\n                }\n            }\n            for (op, &count) in p.op_counts.iter().enumerate() {\n                if count != 0 {\n                    eprintln!(\"heap_profile_nested_op which={} op={} frames={}\",which,op,count);\n                }\n            }\n        }\n    }\n}\n\npub struct Machine<'h> {")
    capture.rewrite(SRC, MACHINE, "    profile_unary_nat: [u64; 8],\n    profile_stack_next: usize,", "    profile_unary_nat: [u64; 8],\n    profile_nested: NestedCensus,\n    profile_stack_next: usize,")
    capture.rewrite(SRC, MACHINE, "            profile_unary_nat: [0; 8],\n            profile_stack_next: 0,", "            profile_unary_nat: [0; 8],\n            profile_nested: NestedCensus::new(),\n            profile_stack_next: 0,")
    capture.rewrite(SRC, MACHINE, "        self.profile_unary_nat = [0; 8];\n        self.profile_stack_next = 0;", "        self.profile_unary_nat = [0; 8];\n        self.profile_nested = NestedCensus::new();\n        self.profile_stack_next = 0;")
    capture.rewrite(SRC, MACHINE, "    pub(crate) fn trace_geometry(&self) {", "    pub(crate) fn profile_nested_enter(&mut self, v: Val, mark: usize) -> ([usize; 4], usize) {\n        let kind = self.kind_of(v).map_or(63, |k| k as usize);\n        self.profile_nested.enter(mark, kind)\n    }\n\n    pub(crate) fn profile_nested_exit(&mut self, old: ([usize; 4], usize)) {\n        self.profile_nested.exit(old);\n    }\n\n    pub(crate) fn profile_nested_op(&mut self, op: u8, enter: bool) {\n        if enter { self.profile_nested.op_counts[op as usize] += 1; }\n        else { self.profile_nested.op_counts[op as usize] -= 1; }\n    }\n\n    pub(crate) fn trace_geometry(&self) {")
    capture.rewrite(SRC, MACHINE, "        if to > self.high {\n            if to > self.ends[1].0 {", "        if to > self.high {\n            self.profile_nested.snapshot(to, self.context, to > self.ends[1].0);\n            if to > self.ends[1].0 {")
    capture.rewrite(SRC, MACHINE, "        for &kind in Kind::ALL {", "        self.profile_nested.report();\n        for &kind in Kind::ALL {")
    capture.rewrite(SRC, RUN, "        let (mark, outer) = (self.sp, self.r);\n        (self.r.wp, self.r.floor, self.r.once) = (mark, mark + RECORD, 0);", "        let (mark, outer) = (self.sp, self.r);\n        let profile_saved = self.profile_nested_enter(v, mark);\n        (self.r.wp, self.r.floor, self.r.once) = (mark, mark + RECORD, 0);")
    capture.rewrite(SRC, RUN, "        let head = self.steps(self.fixed(LOOK, v.0));\n        (self.sp, self.r) = (mark, outer);\n        head", "        let head = self.steps(self.fixed(LOOK, v.0));\n        self.profile_nested_exit(profile_saved);\n        (self.sp, self.r) = (mark, outer);\n        head")
    capture.rewrite(SRC, NATIVE, "        let op = row.op;\n        let (mut literals, mut known)", "        let op = row.op;\n        self.profile_nested_op(op, true);\n        let profile_result = (|| {\n        let (mut literals, mut known)")
    capture.rewrite(SRC, NATIVE, "        self.beta(\n            Env { top: self.sp, lv },\n            body,\n            Args::Values(parts.from(1)),\n            mode,\n        )\n    }\n}\n\n#[cfg(test)]\nmod tests {", "        self.beta(\n            Env { top: self.sp, lv },\n            body,\n            Args::Values(parts.from(1)),\n            mode,\n        )\n        })();\n        self.profile_nested_op(op, false);\n        profile_result\n    }\n}\n\n#[cfg(test)]\nmod tests {")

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
              "scope": "observation-only nested execute and operation high-water/refusal and prior allocation/HYP census; no strict-corpus completion claim"}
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
            current["hyp"] = []
            current["stack_samples"] = []
            current["nested"] = {}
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
        m = re.search(r"heap_profile_unary_nat attempts=(\d+) reads_missing=(\d+) shape_admitted=(\d+) completed=(\d+) anchor_stored=(\d+) anchor_requests=(\d+) anchor_lookups=(\d+) anchor_hits=(\d+)", line)
        if m and current is not None:
            current["unary_nat"] = dict(zip(("attempts","reads_missing","shape_admitted","completed","anchor_stored","anchor_requests","anchor_lookups","anchor_hits"),map(int,m.groups())))
        m = re.search(r"heap_profile_unary_cache rows=(\d+) capacity=(\d+) taken=(\d+) reserved=(\d+)", line)
        if m and current is not None:
            current["unary_cache"] = dict(zip(("rows","capacity","taken","reserved"),map(int,m.groups())))
        m = re.search(r"heap_profile_hyp_totals words=(\d+) fresh=(\d+) attempts=(\d+) completed=(\d+) omitted=(\d+)", line)
        if m and current is not None:
            current["hyp_totals"] = dict(zip(("words","fresh","attempts","completed","omitted"),map(int,m.groups())))
        m = re.search(r"heap_profile_hyp cases=(\d+) sort=(\d+) case_tag=(\d+) on_tag=(\d+) case_closed=(\d+) on_closed=(\d+) attempts=(\d+) completed=(\d+) fresh=(\d+) words=(\d+)", line)
        if m and current is not None:
            current["hyp"].append(dict(zip(("cases","sort","case_tag","on_tag","case_closed","on_closed","attempts","completed","fresh","words"),map(int,m.groups()))))
        m = re.search(r"heap_profile_stack at=(\d+) base=(\d+) return=(\d+) memo=(\d+) update=(\d+) base_count=(\d+) compact=(\d+) valid=(\d+)", line)
        if m and current is not None:
            current["stack_samples"].append(dict(zip(("at","base","return","memo","update","base_count","compact","valid"),map(int,m.groups()))))
        m = re.search(r"heap_profile_nested which=(admitted|refused) at=(\d+) depth=(\d+) root=(\d+) base=(\d+) kind=(\d+) suspended=(\d+) active=(\d+) pre=(\d+) ops=(\d+) valid=(\d+) bad=(\d+)", line)
        if m and current is not None:
            current["nested"][m[1]] = dict(zip(("at","depth","root","base","kind","suspended","active","pre","ops","valid","bad"),map(int,m.groups()[1:])))
            current["nested"][m[1]]["kinds"] = []
            current["nested"][m[1]]["operations"] = []
        m = re.search(r"heap_profile_nested_kind which=(admitted|refused) kind=(\d+) words=(\d+) frames=(\d+)", line)
        if m and current is not None:
            current["nested"][m[1]]["kinds"].append(dict(zip(("kind","words","frames"),map(int,m.groups()[1:]))))
        m = re.search(r"heap_profile_nested_op which=(admitted|refused) op=(\d+) frames=(\d+)", line)
        if m and current is not None:
            current["nested"][m[1]]["operations"].append(dict(zip(("op","frames"),map(int,m.groups()[1:]))))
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
    hyp_reconciled = bool(records) and all(
        "hyp_totals" in r and r["hyp_totals"]["omitted"] == 0 and
        all(sum(h[field] for h in r["hyp"]) == r["hyp_totals"][field] for field in ("words","fresh","attempts","completed")) and
        all(h["attempts"] >= h["completed"] >= h["fresh"] for h in r["hyp"]) and
        all(r["hyp_totals"][field] == sum(s[field] for s in r["sites"] if s["kind"] == "Elim" and s["file"].replace(chr(92),"/").endswith("/run.rs")) for field in ("words","fresh"))
        for r in records)
    stack_valid = bool(records) and all(
        all(q["valid"] == 1 and q["base_count"] == 1 and q["base"] <= q["at"] and q["compact"] <= q["update"] and 4 * (q["return"]+q["memo"]+q["update"]) <= q["at"]-q["base"]+4 for q in r["stack_samples"]) and
        all(b["at"] > a["at"] for a,b in zip(r["stack_samples"],r["stack_samples"][1:]))
        for r in records)
    # Require at least one real sampled active lowered run across the fixture.
    stack_valid = stack_valid and any(r["stack_samples"] for r in records)
    unary_counts_valid = bool(records) and all(
        "unary_nat" in r and r["unary_nat"]["attempts"] >= r["unary_nat"]["shape_admitted"] >= r["unary_nat"]["completed"] and
        r["unary_nat"]["reads_missing"] <= r["unary_nat"]["attempts"] - r["unary_nat"]["shape_admitted"] and
        r["unary_nat"]["anchor_stored"] <= r["unary_nat"]["anchor_requests"] and
        r["unary_nat"]["anchor_hits"] <= r["unary_nat"]["anchor_lookups"] and
        "unary_cache" in r and r["unary_cache"]["rows"] in (0,131072) and
        r["unary_cache"]["taken"] <= r["unary_cache"]["rows"] and
        r["unary_cache"]["reserved"] <= r["external_charged"] and
        ((r["unary_cache"]["rows"] == 0 and r["unary_cache"]["reserved"] == 0 and r["unary_cache"]["capacity"] == 0)
         or (r["unary_cache"]["rows"] == 131072 and r["unary_cache"]["capacity"] == 131072 and
             r["unary_cache"]["reserved"] >= 3*r["unary_cache"]["capacity"]+16))
        for r in records)
    report["unary_counts_valid"] = unary_counts_valid
    report["hyp_site_reconciled"] = hyp_reconciled
    report["sampled_run_spines_valid"] = stack_valid

    def nest_valid(r, label):
        q = r["nested"][label]
        if q["at"] == 0:
            return label == "refused" and q["bad"] == 0
        return (
            q["valid"] == 1 and q["bad"] == 0 and
            q["at"] == r["context"] + q["pre"] + q["suspended"] + q["active"] and
            q["root"] == r["context"] + q["pre"] and q["base"] == q["root"] + q["suspended"] and
            sum(k["words"] for k in q["kinds"]) == q["suspended"] and
            sum(k["frames"] for k in q["kinds"]) == max(0,q["depth"]-1) and
            sum(o["frames"] for o in q["operations"]) == q["ops"] and
            (q["at"] == r["stack_high"] if label == "admitted" else q["at"] > r["stack_high"])
        )
    nested_valid = bool(records) and all(
        set(r["nested"]) == {"admitted","refused"} and all(nest_valid(r,label) for label in ("admitted","refused"))
        for r in records)
    report["nested_stack_spans_reconciled"] = nested_valid
    report["actual_suspended_execute_observed"] = any(r["nested"].get("admitted",{}).get("depth",0)>1 for r in records)

    (out/"allocation-records.json").write_text(json.dumps(records,indent=2)+"\n",encoding="utf-8")
    windows = platform.system() == "Windows"
    # Accept exactly the known success/failure boundary, not arbitrary process failure.
    if windows:
        matching = report["baseline_exit"] != 0 and report["profile_exit"] != 0 and all("assertion `left == right` failed: yes: Some(\"Tails.\")" in s and "left: 3" in s and "right: 0" in s for s in (baseline,log)) and "task resource=Some(Memory)" in log and any((8_300_000 <= r["total"] + r["external_charged"] <= 8_388_608) or (2_070_000 <= r["stack_high"] <= 2_097_152) for r in records)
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
    return int(not (report["toolchain_exit"] == 0 and matching and reconciled and site_reconciled and hyp_reconciled and stack_valid and unary_counts_valid and nested_valid and report["complete_io"]))

if __name__ == "__main__":
    raise SystemExit(main())
