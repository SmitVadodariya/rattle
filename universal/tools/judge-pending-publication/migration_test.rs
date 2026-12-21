// SPDX-License-Identifier: Apache-2.0
use super::*;
use crate::heap_tables::{listed,table_places};
include!("real_fixture.rs");
const DECOMMIT:u32=0x4000;
const NATIVE_FREE:u32=0x10000;
fn fresh(x:InternedWide)->LiveWide{
    match x{InternedWide::Fresh(v)=>v,InternedWide::Reused(_)=>panic!("physical fixture objects were required to be distinct")}
}
fn numeric_rows(t:&RoutedRows)->Vec<u64>{
    t.cells.with_range(0..t.stamps.len(),|p|p.iter().map(Cell::get).collect()).unwrap()
}
fn h(words:&[u64])->u64 { mix(limbs_mixed(words,|w|*w),Header::new(Kind::Big,words.len(),0).0) }

#[test]
fn actual_full_hot_promotion_rehashes_live_rows_and_retires_old_owner(){
    let fixtures=physical_fixture();
    let mut heap=WideHeap::reserve(1<<19).unwrap();
    let old=fresh(heap.intern_big(&fixtures[0]).unwrap());
    heap.retire_generation();
    let tokens=fixtures.iter().map(|w|fresh(heap.intern_big(w).unwrap())).collect::<Vec<_>>();
    let mut table=RoutedWideTables::first_size().unwrap();
    for t in tokens.iter().take(511){table.index_live(&heap,Tier::Hot,t).unwrap();}
    let incoming=&tokens[511];
    table.index_live(&heap,Tier::Far,incoming).unwrap();
    let expected_hash=h(&fixtures[511]);
    let slot = table_places(10,expected_hash).find(|&i|table.hot.read(i).unwrap()==0).unwrap();
    let old_base=table.hot.cells.base.as_ptr().addr();
    let before=numeric_rows(&table.hot);
    assert_eq!(before.iter().filter(|&r| *r!=0).count(),511);
    let first_slot=before.iter().position(|&r|r!=0).unwrap();

    // Cold old physical page: check the real native mapping fails while
    // the old table is still selected; no new owner is installed or linked.
    let page=table.hot.cells.page;
    let cold=if slot*WORD_BYTES<page{page}else{0};
    let ptr=table.hot.cells.base.as_ptr().wrapping_add(cold);
    assert_ne!(unsafe{VirtualFree(ptr.cast(),page,DECOMMIT)},0);
    assert_eq!(query(ptr.addr()).unwrap().state,RESERVE);
    assert!(matches!(table.hot.grow_with_pending(&heap,slot,expected_hash,incoming),Err(SpanError::Uncommitted)));
    assert_eq!(table.hot.cells.base.as_ptr().addr(),old_base);
    assert_eq!(table.hot.taken,511);assert_eq!(table.hot.bits,10);assert_eq!(table.met,0);
    assert_eq!(unsafe{VirtualAlloc(ptr.cast(),page,COMMIT,READ_WRITE)},ptr.cast());
    let first_cold=cold/WORD_BYTES;
    let after_last=first_cold+page/WORD_BYTES;
    table.hot.cells.with_range(first_cold..after_last,|p|p.iter().zip(&before[first_cold..after_last]).for_each(|(c,w)|c.set(*w))).unwrap();
    assert_eq!(numeric_rows(&table.hot),before);

    let current=table.hot.stamps[first_slot].replace(RowStamp::Live(old)).unwrap();
    assert!(matches!(table.hot.grow_with_pending(&heap,slot,expected_hash,incoming),Err(SpanError::Retired)));
    assert_eq!(table.hot.cells.base.as_ptr().addr(),old_base);
    assert_eq!(numeric_rows(&table.hot),before);
    table.hot.stamps[first_slot]=Some(current);
    let mut other=WideHeap::reserve(1<<19).unwrap();
    let foreign=fresh(other.intern_big(&fixtures[0]).unwrap());
    let current=table.hot.stamps[first_slot].replace(RowStamp::Live(foreign)).unwrap();
    assert!(matches!(table.hot.grow_with_pending(&heap,slot,expected_hash,incoming),Err(SpanError::WrongOwner)));
    assert_eq!(table.hot.cells.base.as_ptr().addr(),old_base);
    assert_eq!(numeric_rows(&table.hot),before);
    table.hot.stamps[first_slot]=Some(current);

    let mut observed=Vec::new();
    let got=table.lookup(&heap,listed(expected_hash),1,2,&fixtures[511],|t|observed.push(t)).unwrap().expect("far promotion");
    assert_eq!(observed,[Tier::Hot,Tier::Near,Tier::Far]);
    assert!(Rc::ptr_eq(&got.identity,&incoming.identity));
    assert_eq!(table.met,1);
    assert_eq!(table.hot.bits,12);
    assert_eq!(table.hot.taken,512);
    let grown_base=table.hot.cells.base.as_ptr().addr();
    assert_ne!(grown_base,old_base);
    assert_eq!(query(old_base).unwrap().state,NATIVE_FREE);
    assert_eq!(query(grown_base).unwrap().state,COMMIT);

    let numeric=numeric_rows(&table.hot);
    assert_eq!(numeric.len(),4096);
    assert_eq!(numeric.iter().filter(|&r|*r!=0).count(),512);
    for (i,w) in fixtures.iter().enumerate(){
        let hash=h(w);
        let mut order=Vec::new();
        let got=table.lookup(&heap,listed(hash),1,2,w,|r|order.push(r)).unwrap().expect("live grown-table hit");
        assert_eq!(order,[Tier::Hot]);
        assert!(Rc::ptr_eq(&got.identity,&tokens[i].identity));
    }
    assert_eq!(table.met,1);
    let bytes=numeric.iter().flat_map(|w|w.to_le_bytes()).collect::<Vec<_>>();
    std::fs::write(std::env::var_os("NATIVE_MIGRATION_OUTPUT").unwrap(),bytes).unwrap();
    drop(table);
    assert_eq!(query(grown_base).unwrap().state,NATIVE_FREE);
    println!("native_hot_growth valid_lives=512 old_slots=1024 grown_slots=4096 old_bits=10 grown_bits=12 native_cold_source_aborted=true retired_stamp_aborted=true foreign_stamp_aborted=true old_rows_unchanged_on_failure=true install_then_retire=true exact_opaque_identities=true far_promotions=1 grown_table_freed=true");
}
