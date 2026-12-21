// SPDX-License-Identifier: Apache-2.0
use super::*;
use std::collections::BTreeSet;

fn fixture_data() -> Vec<[u64;4]> {
    let mut seen = BTreeSet::new();
    let out = include_bytes!("far_fixture.bin").windows(32).filter_map(|w| {
        let p: [u64; 4] = std::array::from_fn(|k|u64::from_le_bytes(w[k*8..(k+1)*8].try_into().unwrap()));
        (p[3] != 0 && seen.insert(p)).then_some(p)
    }).take(48000).collect::<Vec<_>>();
    assert_eq!(out.len(),48000);
    out
}
fn words(t: &RoutedRows) -> Vec<u64> {
    t.cells.with_range(0..t.stamps.len(), |cells| cells.iter().map(Cell::get).collect()).unwrap()
}
fn export(name: &str, words: &[u64]) {
    let dir = std::env::var_os("NATIVE_FAR_OUTPUT").unwrap();
    let bytes = words.iter().flat_map(|v|v.to_le_bytes()).collect::<Vec<_>>();
    std::fs::write(std::path::Path::new(&dir).join(name),bytes).unwrap();
}

fn pressure(data: &[[u64;4]], keep: bool) -> (WideHeap,LowUseFar,Vec<LiveWide>) {
    pressure_in(data, keep, 1 << 19)
}

fn pressure_in(data: &[[u64;4]], keep: bool, heap_words: usize) -> (WideHeap,LowUseFar,Vec<LiveWide>) {
    let mut heap = WideHeap::reserve(heap_words).unwrap();
    let mut table = LowUseFar::with_far_capacity(heap_words / 8).unwrap();
    let mut known = Vec::new();
    for p in &data[..FAR_SLOTS/2] {
        let pend=heap.prepare_big(p).unwrap();
        table.insert_at_near(&heap,&pend).unwrap();
        if table.near.taken==COHORT {
            table.pass_pinned(&mut heap,&pend).unwrap();
        }
        known.push(heap.publish_prepared(pend).unwrap());
        if keep && known.len()==COHORT { table.keep_existing(&heap,&known[64]).unwrap(); }
    }
    assert_eq!((table.far.taken, table.near.taken, table.born, table.held), (32768,0,196608,0));
    (heap,table,known)
}

fn near_without_last(heap: &mut WideHeap, table: &mut LowUseFar, data: &[[u64;4]]) -> LiveWide {
    let mut outer=None;
    for p in &data[FAR_SLOTS/2..FAR_SLOTS/2+COHORT-1] {
        let pend = heap.prepare_big(p).unwrap();
        table.insert_at_near(heap,&pend).unwrap();
        let live = heap.publish_prepared(pend).unwrap();
        if outer.is_none() {
            table.defer_current(heap,&live).unwrap();
            outer=Some(live);
        }
    }
    assert_eq!(table.near.taken,COHORT-1);
    outer.unwrap()
}

#[test]
fn actual_minimum_arenas_rebuild_exact_far_and_preserve_occurrences() {
    let data=fixture_data();
    let (mut heap, mut table, olds)=pressure(&data,true);
    let outside=near_without_last(&mut heap,&mut table,&data);
    let pend=heap.prepare_big(&data[FAR_SLOTS/2+COHORT-1]).unwrap();
    let word=pend.0.row;
    let offset=pend.0.value.payload();
    let before=heap.top;
    assert_eq!(before,245754);
    table.insert_at_near(&heap,&pend).unwrap();
    let tail=table.pass_pinned(&mut heap,&pend).unwrap();
    assert_eq!(heap.top,before);
    assert_eq!((table.near.taken,table.far.taken,table.held,table.met,table.born),(0,8194,2,0,245760));
    let found_pending=words(&table.far).iter().position(|v|*v==word).unwrap();
    assert!(matches!(table.far.stamps[found_pending].as_ref().unwrap().live_for_read(&heap),Err(SpanError::PendingRow)));
    let live=heap.publish_prepared(pend).unwrap();
    assert_eq!(live.value.payload(),offset);
    assert_eq!(heap.top,table.born);
    assert!(Rc::ptr_eq(&table.far.stamps[found_pending].as_ref().unwrap()
        .live_for_read(&heap).unwrap().identity,&live.identity));
    LowUseFar::check_hit(&heap,&table.far,&olds[64]).unwrap();
    assert!(matches!(LowUseFar::check_hit(&heap,&table.far,&olds[73]),Err(SpanError::UnboundRow)));
    let result=words(&table.far);
    let duplicates:Vec<_>=result.iter().enumerate().filter_map(|(slot,&r)|
        (r!=0 && (r & !(!0_u64 << PLACE)) as usize==outside.value.payload()).then_some(slot)).collect();
    assert_eq!(duplicates.len(),2);
    assert_eq!(result[duplicates[0]],result[duplicates[1]]);
    for s in duplicates {
        assert!(Rc::ptr_eq(&table.far.stamps[s].as_ref().unwrap().live_for_read(&heap).unwrap().identity,&outside.identity));
    }
    assert_eq!(tail.iter().filter(|&&x|x!=0).count(),9);
    assert!(words(&table.near).iter().all(|&x|x==0));
    export("low-use-far.bin",&result);
    export("low-use-tail.bin",&tail);
    println!("native_low_use_far original_session_inputs=40960 logical_slots=65536 moved_near=8192 total_far=8194 duplicate_outermost=2 pending_blocked_until_publish=true prior_retained=true prior_discarded=true mapped_tail_nonzero=9 born=245760");
}

#[test]
fn original_minimum_capacity_failure_preserves_exact_candidate_and_earlier_effects() {
    let data=fixture_data();
    let (mut heap, mut table, olds)=pressure(&data,false);
    for v in &olds[64..193] { table.far_hit(&heap,v).unwrap(); }
    assert_eq!(table.met,129);
    let outer=near_without_last(&mut heap,&mut table,&data);
    let pend=heap.prepare_big(&data[FAR_SLOTS/2+COHORT-1]).unwrap();
    let attempted = pend.0.clone();
    let top=heap.top;
    table.insert_at_near(&heap,&pend).unwrap();
    let far=words(&table.far);
    let near=words(&table.near);
    let born=table.born;
    let flag=outer.value.payload()-2;
    let flags_before=heap.arena.with_range(flag..flag+1,|c| c[0].get()).unwrap();
    assert_eq!(flags_before & BIG_LASTS,0);
    assert_eq!(table.pass_pinned(&mut heap,&pend),Err(SpanError::CapacityLimit(Limit::Memory)));
    assert_eq!(words(&table.far),far);
    assert_eq!(words(&table.near),near);
    assert_eq!((table.met,table.born,heap.top),(0,born,top));
    assert!(table.deferred.is_none());
    assert_eq!(table.kept.len(),1);
    assert!(Rc::ptr_eq(&table.kept[0].1.identity,&outer.identity));
    let flags_after=heap.arena.with_range(flag..flag+1,|c| c[0].get()).unwrap();
    assert_eq!(flags_after,flags_before | BIG_LASTS);
    assert!(attempted.minted.get().is_none());
    let at=attempted.value.payload();
    let pending_head=heap.arena.with_range(at-1..at+1,|c| [c[0].get(),c[1].get()]).unwrap();
    assert_eq!(pending_head,[0,data[FAR_SLOTS/2+COHORT-1][0]]);
    let slot=near.iter().position(|&r|r==attempted.row).unwrap();
    let stamp=table.near.stamps[slot].as_ref().unwrap();
    assert!(matches!(stamp.live_for_read(&heap),Err(SpanError::AttemptFaulted)));
    let mut other=WideHeap::reserve(1<<19).unwrap();
    let foreign=other.prepare_big(&data[0]).unwrap();
    assert!(matches!(heap.require_pending(&foreign),Err(SpanError::WrongOwner)));
    assert!(matches!(stamp.live_for_read(&other),Err(SpanError::WrongOwner)));
    assert!(matches!(heap.publish_prepared(pend),Err(SpanError::AttemptFaulted)));
    assert!(attempted.minted.get().is_none());
    assert_eq!(heap.top,top);
    let other_live=other.publish_prepared(foreign).unwrap();
    assert_eq!(other.with_live_wide(&other_live,|w| w.get(0)).unwrap(), Some(data[0][0]));
    assert!(matches!(heap.with_live_wide(&olds[64],|_|()),Err(SpanError::AttemptFaulted)));

    let capacity=table.far.cells.capacity_cells();
    let requested=1usize << grown_table_bits(table.far.bits);
    let state=[Limit::Memory as u64, capacity as u64, requested as u64, table.far.bits as u64,
        table.far.taken as u64, table.near.bits as u64, table.near.taken as u64,
        table.kept.len() as u64, table.kept[0].0, flags_before, flags_after,
        table.held as u64,table.met as u64,u64::from(table.deferred.is_none()),
        table.born as u64,heap.top as u64,attempted.end as u64,pending_head[0],pending_head[1],attempted.row];
    export("growth-failure-far.bin",&far);
    export("growth-failure-near.bin",&near);
    export("growth-failure-state.bin",&state);
    println!("native_high_use_far limit=Memory real_far_hits=129 met_after=0 outermost_retained_once=true actual_lasts_flag=true near_and_far_bytes_stable_inside_failure=true top_and_born_stable=true candidate_finalization_refused=true foreign_origin_rejected=true");
}

fn ready_large_high(
    data: &[[u64;4]],
) -> (WideHeap, LowUseFar, Vec<LiveWide>, LiveWide, PendingId) {
    let (mut heap, mut table, old) = pressure_in(data, false, 1 << 20);
    for live in &old[64..193] { table.far_hit(&heap, live).unwrap(); }
    assert_eq!(table.met,129);
    let outer=near_without_last(&mut heap,&mut table,data);
    let id=heap.prepare_big(&data[FAR_SLOTS/2+COHORT-1]).unwrap();
    table.insert_at_near(&heap,&id).unwrap();
    (heap,table,old,outer,id)
}

#[test]
fn original_high_use_order_grows_at_same_address_and_migrates_pending() {
    let data=fixture_data();
    let (mut heap, mut table, old, outer, id)=ready_large_high(&data);
    let far_base=table.far.cells.base.as_ptr().addr();
    let first_new_page=far_base + FAR_SLOTS * WORD_BYTES;
    assert_eq!(table.far.cells.capacity_cells(), 131072);
    assert_eq!(table.far.cells.committed, FAR_SLOTS * WORD_BYTES);
    assert_eq!(query(first_new_page).unwrap().state,RESERVE);
    let before_top=heap.top;
    let extent=id.0.clone();
    let flag=outer.value.payload()-2;
    let before_flag=heap.arena.with_range(flag..flag+1,|cell| cell[0].get()).unwrap();
    let tail=table.pass_pinned(&mut heap,&id).unwrap();
    let region=query(first_new_page).unwrap();
    assert_eq!((region.state,region.protect,region.allocation),(COMMIT,READ_WRITE,far_base));
    assert_eq!(table.far.cells.base.as_ptr().addr(),far_base);
    assert_eq!(table.far.cells.committed,2*FAR_SLOTS*WORD_BYTES);
    assert_eq!((table.far.bits,table.far.taken,table.near.taken,table.held,table.met),(17,40960,0,0,0));
    assert!(table.deferred.is_none());
    assert_eq!(table.kept.len(),1);
    assert!(Rc::ptr_eq(&table.kept[0].1.identity,&outer.identity));
    let after_flag=heap.arena.with_range(flag..flag+1,|cell| cell[0].get()).unwrap();
    let at=extent.value.payload();
    let raw_before=heap.arena.with_range(at-1..at+1,|cell|[cell[0].get(),cell[1].get()]).unwrap();
    assert_eq!(before_top,heap.top);
    assert_eq!(raw_before[0],0);
    let numeric=words(&table.far);
    let slot=numeric.iter().position(|&row|row==extent.row).unwrap();
    assert!(matches!(table.far.stamps[slot].as_ref().unwrap().live_for_read(&heap),Err(SpanError::PendingRow)));
    let after=heap.publish_prepared(id).unwrap();
    assert!(Rc::ptr_eq(&table.far.stamps[slot].as_ref().unwrap()
        .live_for_read(&heap).unwrap().identity,&after.identity));
    assert!(Rc::ptr_eq(&extent.identity,&after.identity));
    assert_eq!(table.born,heap.top);
    assert_eq!(heap.top,245760);
    for v in [&old[64],&old[73],&outer,&after] {
        LowUseFar::check_hit(&heap,&table.far,v).unwrap();
    }
    assert_eq!(numeric.iter().filter(|&&r|r!=0&&(r & !(!0_u64<<PLACE)) as usize==outer.value.payload()).count(),1);
    assert_eq!(words(&table.far),numeric);
    assert!(words(&table.near).iter().all(|&x|x==0));
    let state=[table.far.cells.capacity_cells() as u64,table.far.bits as u64,table.far.taken as u64,
        table.near.bits as u64,table.near.taken as u64,table.held as u64,table.met as u64,
        u64::from(table.deferred.is_none()),table.kept.len() as u64,table.kept[0].0,
        before_flag,after_flag,table.born as u64,before_top as u64,heap.top as u64,
        raw_before[0],raw_before[1],after.header.0,extent.row];
    export("growth-success-far.bin",&numeric);
    export("growth-success-tail.bin",&tail);
    export("growth-success-state.bin",&state);
    println!("native_high_success actual_hits=129 original_alloc_base_stable=true new_half_committed_rw=true slots=131072 live_rows=40960 old_stamps_preserved=true pending_publish_order_preserved=true");
}

#[link(name="kernel32")]
unsafe extern "system" {
    fn VirtualProtect(at:*mut c_void, len:usize, new:u32, old:*mut u32) -> i32;
}
fn protect_first_page(owner: &mut Arena, access: u32) -> u32 {
    let mut old=0;
    // Test-only fault placement on the sole &mut owner before constructing
    // any new native slice; the API changes protection, not commitment.
    assert_ne!(unsafe{VirtualProtect(owner.base.as_ptr().cast(),owner.page,access,&mut old)},0);
    old
}

#[test]
fn native_late_near_protection_failure_keeps_completed_far_grow_unpublished_candidate() {
    let data=fixture_data();
    let (mut heap, mut table, _old, outer, id)=ready_large_high(&data);
    let numeric_near=words(&table.near);
    let far_base=table.far.cells.base.as_ptr().addr();
    let top=heap.top;
    let born=table.born;
    let native_page=table.near.cells.base.as_ptr().addr();
    let mut reset_ledger=HeapReadiness::begin_for_explicit_limit(heap.arena.capacity_cells()-64).unwrap();
    let old_generation=heap.generation.clone();
    assert_eq!(heap.rest_readable_while_observing(&mut reset_ledger,0,|_,_,_| -> () { panic!("pending reset audited") }),
        Err(SpanError::PendingRow));
    assert!(Rc::ptr_eq(&old_generation,&heap.generation));
    assert_eq!(protect_first_page(&mut table.near.cells,NO_ACCESS),READ_WRITE);
    assert_eq!(query(native_page).unwrap().state,COMMIT);
    assert_eq!(query(native_page).unwrap().protect,NO_ACCESS);
    let result=table.pass_pinned(&mut heap,&id);
    assert_eq!(protect_first_page(&mut table.near.cells,READ_WRITE),NO_ACCESS);
    assert_eq!(result,Err(SpanError::Protection));
    assert_eq!((table.far.bits,table.far.taken),(17,32768));
    assert_eq!(table.far.cells.base.as_ptr().addr(),far_base);
    assert_eq!((heap.top,table.born,table.met,table.held),(top,born,0,0));
    assert!(table.deferred.is_none());
    assert_eq!(table.kept.len(),1);
    assert!(Rc::ptr_eq(&table.kept[0].1.identity,&outer.identity));
    assert_eq!(words(&table.near),numeric_near);
    assert!(id.0.minted.get().is_none());
    assert_eq!(heap.rest_readable_while_observing(&mut reset_ledger,0,|_,_,_| -> () { panic!("failed reset audited") }),
        Err(SpanError::AttemptFaulted));
    assert!(Rc::ptr_eq(&old_generation,&heap.generation));
    assert!(matches!(heap.publish_prepared(id),Err(SpanError::AttemptFaulted)));
    export("growth-before-copy.bin",&words(&table.far));
    println!("native_late_failure protected_still_committed=true grown_far_installed=true native_far_base_stable=true near_bytes_unchanged=true no_candidate_publish=true");
}

#[test]
fn original_heap_rest_ranges_zero_through_currently_borrowed_native_cell() {
    let xs=fixture_data();
    let (mut heap, mut tables, old)=pressure_in(&xs,false,1<<20);
    let mut logical=HeapReadiness::begin_for_explicit_limit(heap.arena.capacity_cells()-64).unwrap();
    for v in &old { logical.note_prepared(v.end).unwrap(); }
    for v in &old[64..193] { tables.far_hit(&heap,v).unwrap(); }
    for (i, words) in xs[FAR_SLOTS/2..FAR_SLOTS/2+COHORT].iter().enumerate() {
        let id=heap.prepare_big(words).unwrap();
        logical.note_prepared(id.0.end).unwrap();
        tables.insert_at_near(&heap,&id).unwrap();
        if i+1 == COHORT { tables.pass_pinned(&mut heap,&id).unwrap(); }
        let live=heap.publish_prepared(id).unwrap();
        if i == 0 { tables.defer_current(&heap,&live).unwrap(); }
    }
    let old_generation=heap.generation.clone();
    let before_top=heap.top;
    let before_end=logical.logical;
    assert_eq!((before_top,before_end),(245760,294930));
    let probe=before_top-10;
    let from=RESET_USUAL;
    let value=heap.arena.with_range(probe..probe+1,|c|c[0].get()).unwrap();
    assert_ne!(value,0);
    assert_eq!(heap.rest_readable_while_observing(&mut logical,probe,|_,_,_| -> () { panic!("cold range audited") }),
        Err(SpanError::Uncommitted));
    assert!(Rc::ptr_eq(&old_generation,&heap.generation));
    assert_eq!((heap.top,logical.logical),(before_top,before_end));
    assert_eq!(heap.arena.with_range(probe..probe+1,|c|c[0].get()).unwrap(),value);
    // Bring the previously logical Linux preload frontier into actual native
    // ready storage. This is setup, not part of readable release.
    heap.arena.native_commit_through(before_end).unwrap();
    let physical_before=heap.arena.committed;
    let read_one=|arena:&Arena,i| arena.with_range(i..i+1,|w|w[0].get()).unwrap();
    let left_before=read_one(&heap.arena,from-1);
    let right_before=read_one(&heap.arena,before_end);
    let prior = heap.arena.with_range(from..before_end, |cells| cells.iter().map(Cell::get).collect::<Vec<_>>()).unwrap();
    let far_before = words(&tables.far);
    let (plan, old_value, zero, at, after)=heap.rest_readable_while_observing(&mut logical,probe,
        |plan, checked, lease| {
            let same_addr=std::ptr::from_ref(lease.cell).addr();
            assert_eq!(lease.address_before,same_addr);
            let all=checked.iter().map(Cell::get).collect::<Vec<_>>();
            (plan,lease.value_before,lease.cell.get(),same_addr,all)
        }).unwrap();
    assert_eq!((old_value,zero),(value,0));
    assert!(after.iter().all(|&x|x==0));
    let native=query(at).unwrap();
    assert_eq!((native.state,native.protect),(COMMIT,READ_WRITE));
    assert_eq!(heap.arena.committed,physical_before);
    assert_eq!(heap.top,0);
    assert_eq!(logical.logical,from);
    assert_eq!(words(&tables.far),far_before); // only heap component, no table reset
    // Drop the observing Rc so old weak capabilities test the retired state,
    // rather than artificially keeping the old identity allocated.
    drop(old_generation);
    assert!(matches!(heap.with_live_wide(&old[64],|_|()),Err(SpanError::Retired)));
    let left_after=read_one(&heap.arena,from-1);
    let right_after=read_one(&heap.arena,before_end);
    assert_eq!((left_before,right_before),(left_after,right_after));
    let state=[plan.phases[0].start as u64,plan.phases[0].end as u64,plan.phases[1].start as u64,plan.phases[1].end as u64,
        before_end as u64,logical.logical as u64,before_top as u64,heap.top as u64,probe as u64,old_value,zero,logical.idle as u64,
        left_before,left_after,right_before,right_after,1];
    export("rest-heap-before.bin",&prior);
    export("rest-heap-after.bin",&after);
    export("rest-heap-state.bin",&state);
    println!("native_heap_rest borrow_readable_zero=true raw_address_stable=true commit_charge_unchanged=true physical_commit_bytes={} logical_before={} logical_after={} phases=2 cold_release_no_mutation=true old_live_revoked=true",physical_before,before_end,logical.logical);
}

#[test]
fn grown_far_rest_preserves_middle_raw_cells_and_retires_only_table_stamps() {
    let xs=fixture_data();
    let (mut heap, mut table, old)=pressure_in(&xs,false,1<<20);
    let mut ledger=HeapReadiness::begin_for_explicit_limit(heap.arena.capacity_cells()-64).unwrap();
    for v in &old { ledger.note_prepared(v.end).unwrap(); }
    for v in &old[64..193] { table.far_hit(&heap,v).unwrap(); }
    let mut finishing=None;
    for (i, words) in xs[FAR_SLOTS/2..FAR_SLOTS/2+COHORT].iter().enumerate() {
        let id=heap.prepare_big(words).unwrap();
        ledger.note_prepared(id.0.end).unwrap();
        table.insert_at_near(&heap,&id).unwrap();
        if i+1==COHORT {
            table.pass_pinned(&mut heap,&id).unwrap();
            assert_eq!(table.rest_far_readable(&heap,&ledger,[0,1024,65536],|_,_,_| -> () {
                panic!("pending table rest performed")
            }),Err(SpanError::PendingRow));
        }
        let live=heap.publish_prepared(id).unwrap();
        if i == 0 { table.defer_current(&heap,&live).unwrap(); }
        finishing=Some(live);
    }
    let end_live=finishing.unwrap();
    assert_eq!((ledger.logical,heap.top),(294930,245760));
    let before=words(&table.far);
    let (bits_before,most_before,taken_before)=(table.far.bits,table.far.most,table.far.taken);
    assert_eq!((bits_before,most_before,taken_before),(17,17,40960));
    let ranges=[0..1024,1024..65536,65536..131072];
    let probes=ranges.map(|span| span.into_iter().find(|&i|before[i]!=0).unwrap());
    let base=table.far.cells.base.as_ptr().addr();
    let commit=table.far.cells.committed;

    // A real inaccessible committed page must refuse before prefix/tail
    // mutation or removal of stamps; no view is held across the test mutator.
    assert_eq!(protect_first_page(&mut table.far.cells,NO_ACCESS),READ_WRITE);
    let denied=table.rest_far_readable(&heap,&ledger,probes,|_,_,_| -> () {panic!("cold rest invoked")});
    assert_eq!(protect_first_page(&mut table.far.cells,READ_WRITE),NO_ACCESS);
    assert_eq!(denied,Err(SpanError::Protection));
    assert_eq!(words(&table.far),before);
    assert_eq!((table.far.bits,table.far.most,table.far.taken),(17,17,40960));

    let (plan,values,same,after)=table.rest_far_readable(&heap,&ledger,probes,|plan,raw,leases| {
        let values=std::array::from_fn::<_,3,_>(|i| (leases[i].value_before,leases[i].cell.get()));
        let same=std::array::from_fn::<_,3,_>(|i| u64::from(leases[i].address_before==
            std::ptr::from_ref(leases[i].cell).addr()));
        (plan,values,same,raw.iter().map(Cell::get).collect::<Vec<_>>())
    }).unwrap();
    assert_eq!(plan.tail,[131072..131072,65536..131072]);
    assert_eq!(plan.prefix_clear,[1024,0]);
    assert_eq!(plan.resulting_most,16);
    assert_eq!((table.far.bits,table.far.most,table.far.taken),(10,16,0));
    assert_eq!(table.far.stamps.len(),1024);
    assert!(table.far.stamps.iter().all(Option::is_none));
    assert!(after[..1024].iter().all(|&v|v==0));
    assert_eq!(after[1024..65536],before[1024..65536]);
    assert!(after[65536..].iter().all(|&v|v==0));
    assert_eq!(same,[1,1,1]);
    assert_eq!([values[0].1,values[1].1,values[2].1],[0,values[1].0,0]);
    assert_eq!(table.far.cells.base.as_ptr().addr(),base);
    assert_eq!(table.far.cells.committed,commit);
    for i in probes {
        let page=query(base+i*WORD_BYTES).unwrap();
        assert_eq!((page.state,page.protect),(COMMIT,READ_WRITE));
    }
    assert!(matches!(LowUseFar::check_hit(&heap,&table.far,&end_live),Err(SpanError::UnboundRow)));
    assert_eq!(heap.with_live_wide(&end_live,|w|w.get(0)).unwrap(),Some(xs[FAR_SLOTS/2+COHORT-1][0]));
    let state=[plan.tail[0].start as u64,plan.tail[0].end as u64,plan.tail[1].start as u64,plan.tail[1].end as u64,
        plan.prefix_clear[0] as u64,plan.prefix_clear[1] as u64,bits_before as u64,most_before as u64,taken_before as u64,
        table.far.bits as u64,table.far.most as u64,table.far.taken as u64,
        probes[0] as u64,values[0].0,values[0].1,probes[1] as u64,values[1].0,values[1].1,
        probes[2] as u64,values[2].0,values[2].1,same[0],same[1],same[2]];
    export("rest-far-before.bin",&before);
    export("rest-far-after.bin",&after);
    export("rest-far-state.bin",&state);
    println!("native_far_rest raw_cells_same_address=true prefix_and_tail_read_zero=true middle_stale_bytes_identical=true old_table_stamps_retired=true heap_separate=true native_commit_unchanged=true cold_and_pending_preflight_refused=true");
}
