// SPDX-License-Identifier: Apache-2.0
use super::*;
use crate::heap_tables::{listed, table_places};
include!("real_fixture.rs");

fn published(item: InternedWide) -> LiveWide {
    match item { InternedWide::Fresh(live) => live, InternedWide::Reused(_) => panic!("new fixture") }
}

fn raw(heap: &WideHeap, i: usize) -> u64 {
    heap.arena.with_range(i..i+1, |cells| cells[0].get()).unwrap()
}

#[test]
fn actual_rows_duplicate_provisional_without_opening_and_publish_together() {
    let fixture=physical_fixture();
    let (before, parts)=(&fixture[0], &fixture[1]);
    let mut heap=WideHeap::reserve(1<<19).unwrap();
    let previous=published(heap.intern_big(before).unwrap());
    let mut tables=RoutedWideTables::first_size().unwrap();
    let prior=tables.index_live(&heap,Tier::Far,&previous).unwrap();
    let prior_word=tables.far.read(prior).unwrap();
    let pending=heap.prepare_big(parts).unwrap();
    let at=pending.0.value.payload();
    let header=Header::new(Kind::Big, parts.len(), 0);
    let hash=mix(limbs_mixed(parts, |w| *w), header.0);
    let row=hash & (!0_u64 << PLACE) | at as u64;
    assert_eq!(heap.top, previous.end);
    assert_eq!(at,wide_limb_start(previous.end).unwrap());
    assert_eq!(raw(&heap,at-1),0);
    assert_eq!(raw(&heap,at),parts[0]);
    assert!(pending.0.minted.get().is_none());
    assert!(matches!(heap.prepare_big(parts),Err(SpanError::PendingRow)));

    let near=tables.stage_pending_near(&heap,&pending).unwrap();
    let expected=table_places(10,hash).filter(|&s| s!=prior).take(2).collect::<Vec<_>>();
    let kept=tables.copy_pending_from_near(&heap,&pending,near).unwrap();
    let migrated=tables.copy_pending_from_near(&heap,&pending,near).unwrap();
    assert_eq!(&[kept,migrated][..],expected.as_slice());
    assert_ne!(kept,migrated);
    assert_eq!(tables.near.read(near).unwrap(),row);
    assert_eq!(tables.far.read(kept).unwrap(),row);
    assert_eq!(tables.far.read(migrated).unwrap(),row);
    assert_eq!(tables.far.taken,3);
    assert!(matches!(tables.near.find(&heap,hash,header,parts),Err(SpanError::PendingRow)));
    assert!(matches!(tables.far.find(&heap,hash,header,parts),Err(SpanError::PendingRow)));
    assert!(matches!(tables.lookup(&heap,listed(hash),0,1,parts, |_|{}),Err(SpanError::PendingRow)));
    assert_eq!(tables.hot.taken,0);
    assert_eq!(heap.top,previous.end);

    // The real finish helper must zero the stale numeric padding and store
    // the header before the owner advances top and resolves the slot receipts.
    heap.arena.with_range(previous.end..previous.end+1,|c| c[0].set(0x1122)).unwrap();
    let live=heap.publish_prepared(pending).unwrap();
    assert_eq!(heap.top,extent_end(at,parts.len()).unwrap());
    assert_eq!(raw(&heap,previous.end),0);
    assert_eq!(raw(&heap,at-1),header.0);
    assert_eq!(tables.far.read(prior).unwrap(),prior_word);
    for slot in [kept,migrated] {
        assert_eq!(tables.far.read(slot).unwrap(),row);
        let same=tables.far.stamps[slot].as_ref().unwrap().live_for_read(&heap).unwrap();
        assert!(Rc::ptr_eq(&same.identity,&live.identity));
    }
    let near_live=tables.lookup(&heap,listed(hash),0,1,parts, |_|{}).unwrap().ok().unwrap();
    let far_live=tables.far.find(&heap,hash,header,parts).unwrap().ok().unwrap();
    assert!(Rc::ptr_eq(&near_live.identity,&live.identity));
    assert!(Rc::ptr_eq(&far_live.identity,&live.identity));
    assert!(!Rc::ptr_eq(&previous.identity,&live.identity));
    for i in 0..parts.len(){assert_eq!(heap.with_live_wide(&live, |w| w.get(i)).unwrap(), Some(parts[i]));}
    println!("actual_pending_publication slots=3 retained_far=2 normal_lookup_blocked_before=true native_metadata_then_top=true same_identity_after=true unchanged_numeric_occurrences=true no_native_decommit=true");
}

#[test]
fn foreign_and_retired_pending_never_open_even_over_identical_committed_bytes() {
    let fixture=physical_fixture();
    let parts=&fixture[0];
    let mut heap=WideHeap::reserve(1<<19).unwrap();
    let mut other=WideHeap::reserve(1<<19).unwrap();
    let mut tables=RoutedWideTables::first_size().unwrap();
    let old=published(heap.intern_big(parts).unwrap());
    heap.retire_generation();
    let freshly_pending=heap.prepare_big(parts).unwrap();
    let at=freshly_pending.0.value.payload();
    assert_eq!(at,old.value.payload());
    assert_eq!(raw(&heap,at-1),old.header.0);
    assert_eq!(raw(&heap,at),parts[0]);
    let foreign=other.prepare_big(parts).unwrap();
    assert_eq!(foreign.0.row,freshly_pending.0.row);
    assert!(matches!(heap.require_pending(&foreign),Err(SpanError::WrongOwner)));
    assert!(matches!(tables.stage_pending_near(&heap,&foreign),Err(SpanError::WrongOwner)));
    assert_eq!(tables.near.taken,0);
    assert_eq!(heap.top,0);
    let slot=tables.stage_pending_near(&heap,&freshly_pending).unwrap();
    let far=tables.copy_pending_from_near(&heap,&freshly_pending,slot).unwrap();
    assert!(matches!(tables.far.stamps[far].as_ref().unwrap().live_for_read(&heap),Err(SpanError::PendingRow)));
    assert!(matches!(heap.with_live_wide(&old,|_|()),Err(SpanError::Retired)));
    heap.retire_generation();
    assert!(matches!(tables.copy_pending_from_near(&heap,&freshly_pending,slot),Err(SpanError::Retired)));
    assert!(matches!(heap.publish_prepared(freshly_pending),Err(SpanError::Retired)));
    assert!(matches!(tables.far.stamps[far].as_ref().unwrap().live_for_read(&heap),Err(SpanError::Retired)));
    assert_eq!(heap.top,0);
    assert_eq!(other.top,0);
    assert_eq!(raw(&heap,at-1),old.header.0);
    let belongs=other.publish_prepared(foreign).unwrap();
    assert_eq!(belongs.value.payload(),at);
    assert!(matches!(heap.with_live_wide(&belongs,|_|()),Err(SpanError::WrongOwner)));
    println!("actual_pending_rejection physically_same_header_bytes=true same_offset=true foreign_numeric_equal=true stale_and_foreign_before_live_read=true no_native_decommit=true");
}
