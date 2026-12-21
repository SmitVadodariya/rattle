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
    let mut heap = WideHeap::reserve(1 << 19).unwrap();
    let mut table = LowUseFar::minimum().unwrap();
    let mut known = Vec::new();
    for p in &data[..FAR_SLOTS/2] {
        let pend=heap.prepare_big(p).unwrap();
        table.insert_at_near(&heap,&pend).unwrap();
        if table.near.taken==COHORT {
            table.pass_pinned(&heap,&pend).unwrap();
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
    let tail=table.pass_pinned(&heap,&pend).unwrap();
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
fn high_use_real_far_hits_refuse_without_migration_or_live_publication() {
    let data=fixture_data();
    let (mut heap, mut table, olds)=pressure(&data,false);
    for v in &olds[64..193] { table.far_hit(&heap,v).unwrap(); }
    assert_eq!(table.met,129);
    let outer=near_without_last(&mut heap,&mut table,&data);
    let pend=heap.prepare_big(&data[FAR_SLOTS/2+COHORT-1]).unwrap();
    let top=heap.top;
    table.insert_at_near(&heap,&pend).unwrap();
    let far=words(&table.far);
    let near=words(&table.near);
    let born=table.born;
    assert_eq!(table.pass_pinned(&heap,&pend),Err(SpanError::UnsupportedFarGrowth));
    assert_eq!(words(&table.far),far);
    assert_eq!(words(&table.near),near);
    assert_eq!((table.met,table.born,heap.top),(129,born,top));
    assert!(Rc::ptr_eq(&table.deferred.as_ref().unwrap().identity,&outer.identity));
    assert!(pend.0.minted.get().is_none());
    export("growth-failure-far.bin",&far);
    println!("native_high_use_far real_far_hits=129 unsupported_growth_refuses_before_migration=true numeric_tables_unchanged=true candidate_unpublished=true not_linux_failure_bookkeeping_parity=true");
}
