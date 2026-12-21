# SPDX-License-Identifier: Apache-2.0
"""Record exact high-use state from the original disposable Linux fixture."""
import sys
from pathlib import Path
p = Path(sys.argv[1]) / "antt/kernels/judge/src/far_retention_probe.rs"
s = p.read_text()
start = '        let prior_top=m.top;'
receipt = '        written("growth-failure-far.bin",&actual_old);'
assert s.count(start) == s.count(receipt) == 1
s = s.replace(start, start + """
        let flags_before = m.first_over(outer.payload()).get();
        let marker_before = m.first_over(0).get();
""")
s = s.replace(receipt, receipt + """
        let marker_after = m.first_over(0).get();
        assert_eq!(marker_before, marker_after, "fixture root listed bits were already set");
        let pending_at = trace.new_top - 4;
        let raw_pending = m.heap.range(pending_at - 1..pending_at + 1);
        let near = words(&m.near);
        let offered = near.iter().copied().find(|row| *row != 0 && (*row & !HASH) as usize == pending_at).unwrap();
        let state = [
            Limit::Memory as u64, cap as u64, (1_usize << crate::heap_tables::grown_table_bits(m.far.bits)) as u64,
            m.far.bits as u64, m.far.taken as u64, m.near.bits as u64, m.near.taken as u64,
            m.kept.len() as u64, m.kept[0], flags_before, m.first_over(outer.payload()).get(),
            m.held as u64, m.met as u64, u64::from(m.outermost.is_none()), m.born as u64,
            m.top as u64, trace.new_top as u64, raw_pending[0].get(), raw_pending[1].get(), offered,
        ];
        written("growth-failure-near.bin", &near);
        written("growth-failure-state.bin", &state);
        println!("original_high_use_state exact_failed_publication=true root_listed_word_stable=true actual_met={} actual_kept={}", m.met, m.kept.len());
""")
p.write_text(s)
