# SPDX-License-Identifier: Apache-2.0
"""Observe actual Machine::rest on a disposable pinned Linux checkout."""
import sys
from pathlib import Path
root = Path(sys.argv[1]) / "antt/kernels/judge/src"
m = root / "machine.rs"
source = m.read_text()
anchor = "        release(&self.heap.all()[words.min(self.committed)..self.committed]);"
assert source.count(anchor) == 1
m.write_text(source.replace(anchor, """        #[cfg(test)]
        far_retention_probe::note_heap_release(words.min(self.committed),self.committed);\n""" + anchor))
p=root / "far_retention_probe.rs"
s=p.read_text()
anchor='        written("growth-before-copy.bin",&trace.grown_far);'
assert s.count(anchor) == 1
s=s.replace(anchor,anchor+"""
        let before_end=m.committed;
        let before_top=m.top;
        let from=USUAL;
        let probe=before_top-10;
        let raw=m.heap.range(from..before_end);
        let old_cell=&raw[probe-from];
        let same_addr=std::ptr::from_ref(old_cell).addr();
        let old_value=old_cell.get();
        assert_ne!(old_value,0);
        let left_before=m.heap.range(from-1..from)[0].get();
        let right_before=m.heap.range(before_end..before_end+1)[0].get();
        let before=raw.iter().map(Cell::get).collect::<Vec<_>>();
        HEAP_REST_ON.with(|f| assert!(!f.replace(true)));
        HEAP_REST_RANGES.with(|v| v.borrow_mut().clear());
        m.rest();
        HEAP_REST_ON.with(|f| assert!(f.replace(false)));
        let phases=HEAP_REST_RANGES.with(|v| std::mem::take(&mut *v.borrow_mut()));
        assert_eq!(phases.len(),2);
        assert_eq!(std::ptr::from_ref(old_cell).addr(),same_addr);
        assert_eq!(old_cell.get(),0);
        assert_eq!(m.committed,from);
        assert_eq!(m.top,0);
        assert_eq!(m.ready,0);
        let after=raw.iter().map(Cell::get).collect::<Vec<_>>();
        assert!(after.iter().all(|&w| w==0));
        let left_after=m.heap.range(from-1..from)[0].get();
        let right_after=m.heap.range(before_end..before_end+1)[0].get();
        let state=[phases[0].0 as u64,phases[0].1 as u64,phases[1].0 as u64,phases[1].1 as u64,
            before_end as u64,m.committed as u64,before_top as u64,m.top as u64,probe as u64,old_value,
            old_cell.get(),m.idle as u64,left_before,left_after,right_before,right_after,1];
        written("rest-heap-before.bin",&before);
        written("rest-heap-after.bin",&after);
        written("rest-heap-state.bin",&state);
        println!("linux_heap_rest before_logical={} after_logical={} first={:?} second={:?} old_raw_cell_zero=true unchanged_raw_cell_address=true",before_end,m.committed,phases[0],phases[1]);
""")
s += """
thread_local! {
    static HEAP_REST_ON: Flag<bool> = const { Flag::new(false) };
    static HEAP_REST_RANGES: RefCell<Vec<(usize,usize)>> = const { RefCell::new(Vec::new()) };
}
pub(super) fn note_heap_release(from:usize, to:usize) {
    if HEAP_REST_ON.with(Flag::get) {
        HEAP_REST_RANGES.with(|r| r.borrow_mut().push((from,to)));
    }
}
"""
p.write_text(s)
