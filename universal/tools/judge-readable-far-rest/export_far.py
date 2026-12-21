# SPDX-License-Identifier: Apache-2.0
"""Record actual far release and clear points in disposable pinned Linux."""
import sys
from pathlib import Path
root=Path(sys.argv[1])/"antt/kernels/judge/src"
m=root/"machine.rs"
s=m.read_text()
release="            release(&table.rows.all()[1 << bits.min(table.most)..1 << table.most]);"
clear="            table.clear(FIRST);"
assert s.count(release)==s.count(clear)==1
s=s.replace(release,"""            #[cfg(test)]
            far_retention_probe::note_far_release(table.rows.range(0..1).as_ptr().addr(),
                1 << bits.min(table.most), 1 << table.most);
"""+release)
s=s.replace(clear,"""            #[cfg(test)]
            far_retention_probe::note_far_clear(table.rows.range(0..1).as_ptr().addr(),table.bits,table.taken,FIRST);
"""+clear)
m.write_text(s)
p=root/"far_retention_probe.rs"
s=p.read_text()
begin="        HEAP_REST_ON.with(|f| assert!(!f.replace(true)));"
after="        HEAP_REST_ON.with(|f| assert!(f.replace(false)));"
assert s.count(begin)==s.count(after)==1
s=s.replace(begin,"""
        let far_before=(m.far.bits,m.far.most,m.far.taken);
        assert_eq!(far_before,(17,17,40960));
        let far_cells=m.far.rows.range(0..1<<17);
        let far_array=far_cells.iter().map(Cell::get).collect::<Vec<_>>();
        let probes=[0..1024,1024..65536,65536..131072].map(|r|r.into_iter().find(|&i|far_array[i]!=0).unwrap());
        let held=probes.map(|i|&far_cells[i]);
        let addresses=held.map(|cell|std::ptr::from_ref(cell).addr());
        let target=far_cells.as_ptr().addr();
        FAR_REST_TRACE.with(|lane|*lane.borrow_mut()=(target,vec![],vec![]));
"""+begin)
s=s.replace(after,after+"""
        let (_, tail, clear)=FAR_REST_TRACE.with(|lane|std::mem::take(&mut *lane.borrow_mut()));
        assert_eq!(tail,vec![(131072,131072),(65536,131072)]);
        assert_eq!(clear,vec![1024,0]);
        let same=std::array::from_fn::<_,3,_>(|i|u64::from(std::ptr::from_ref(held[i]).addr()==addresses[i]));
        assert_eq!(same,[1,1,1]);
        let raw_after=far_cells.iter().map(Cell::get).collect::<Vec<_>>();
        assert!(raw_after[..1024].iter().all(|&r|r==0));
        assert_eq!(raw_after[1024..65536],far_array[1024..65536]);
        assert!(raw_after[65536..].iter().all(|&r|r==0));
        assert_eq!((m.far.bits,m.far.most,m.far.taken),(10,16,0));
        let far_state=[tail[0].0 as u64,tail[0].1 as u64,tail[1].0 as u64,tail[1].1 as u64,
            clear[0] as u64,clear[1] as u64,far_before.0 as u64,far_before.1 as u64,far_before.2 as u64,
            m.far.bits as u64,m.far.most as u64,m.far.taken as u64,
            probes[0] as u64,far_array[probes[0]],held[0].get(),
            probes[1] as u64,far_array[probes[1]],held[1].get(),
            probes[2] as u64,far_array[probes[2]],held[2].get(),same[0],same[1],same[2]];
        written("rest-far-before.bin",&far_array);
        written("rest-far-after.bin",&raw_after);
        written("rest-far-state.bin",&far_state);
        println!("linux_far_rest raw_addresses_stable=true logical_bits=10 logical_most=16 prefix_and_tail_zero=true stale_middle_preserved=true");
""")
s+="""
type FarTrace=(usize,Vec<(usize,usize)>,Vec<usize>);
thread_local! {
    static FAR_REST_TRACE: RefCell<FarTrace> = const { RefCell::new((0,Vec::new(),Vec::new())) };
}
pub(super) fn note_far_release(p:usize,start:usize,end:usize) {
    FAR_REST_TRACE.with(|lane| {
        let mut s=lane.borrow_mut();
        if p == s.0 { s.1.push((start,end)); }
    });
}
pub(super) fn note_far_clear(p:usize,bits:u32,taken:usize,first:u32) {
    FAR_REST_TRACE.with(|lane| {
        let mut s=lane.borrow_mut();
        if p == s.0 { s.2.push(if (bits,taken)==(first,0) {0} else {1<<first}); }
    });
}
"""
p.write_text(s)
