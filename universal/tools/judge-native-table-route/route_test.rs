// SPDX-License-Identifier: Apache-2.0
use super::*;
use crate::heap_tables::{listed, table_places};
const DECOMMIT:u32=0x4000;
const FREE:u32=0x10000;
fn placed(item:InternedWide)->LiveWide{
    match item { InternedWide::Fresh(v)=>v, InternedWide::Reused(_)=>panic!("wanted fresh literal") }
}
fn withdraw(a:&mut Arena,byte:usize){
    assert_eq!(byte%a.page,0);
    let p=a.base.as_ptr().wrapping_add(byte);
    assert_ne!(unsafe{VirtualFree(p.cast(),a.page,DECOMMIT)},0);
    assert_eq!(query(p.addr()).unwrap().state,RESERVE);
}
fn route(
    t:&mut RoutedWideTables,h:&WideHeap,first:u64,youngest:usize,born:usize,words:&[u64],
)->(Result<Result<LiveWide,usize>,SpanError>,Vec<Tier>){
    let mut seen=vec![];
    let out=t.lookup(h,first,youngest,born,words,|path|seen.push(path));
    (out,seen)
}
fn same(out:Result<Result<LiveWide,usize>,SpanError>,v:&LiveWide){
    let l=out.unwrap().expect("live Machine-table hit");
    assert!(Rc::ptr_eq(&l.identity,&v.identity));
}
#[test]
fn exact_machine_routing_with_checked_windows_row_and_header_cells(){
    let raw=include_bytes!("fixture.bin");
    let words=raw.chunks(8).map(|s|{
        let mut w=[0;8];w[..s.len()].copy_from_slice(s);u64::from_le_bytes(w)
    }).collect::<Vec<_>>();
    let mut owner=WideHeap::reserve(1<<19).unwrap();
    let original=placed(owner.intern_big(&words).unwrap());
    let first_cell=original.value.payload();
    let header_byte=(first_cell-1)*WORD_BYTES;
    let hash=mix(limbs_mixed(&words,|w|*w),original.header.0);
    let mark=listed(hash);
    let home=table_places(10,hash).next().unwrap();
    let base=owner.arena.base.as_ptr().addr();

    // The original at() would construct a complete Window starting at this
    // header; it crosses an actual reserved tail. The selected header cell
    // and payload are separately checked and are nevertheless available.
    assert_eq!(owner.arena.with_window(first_cell-1,|_|()),Err(SpanError::Uncommitted));
    assert_eq!(owner.arena.with_range(first_cell-1..first_cell,|c|c[0].get()),Ok(original.header.0));
    assert_eq!(query(base+owner.arena.committed).unwrap().state,RESERVE);

    let mut near=RoutedWideTables::first_size().unwrap();
    let s=near.index_live(&owner,Tier::Near,&original).unwrap();
    assert_eq!(s,home);
    let (pure,order)=route(&mut near,&owner,mark,7,7,&words);
    assert_eq!(order,[Tier::Near]);same(pure,&original);
    let (unlisted,order)=route(&mut near,&owner,0,1,7,&words);
    assert_eq!(order,[Tier::Near]);same(unlisted,&original);
    let (fallback,order)=route(&mut near,&owner,mark,1,7,&words);
    assert_eq!(order,[Tier::Hot,Tier::Near]);same(fallback,&original);
    assert_eq!(near.met,0);

    let mut far=RoutedWideTables::first_size().unwrap();
    far.index_live(&owner,Tier::Far,&original).unwrap();
    let (hit,order)=route(&mut far,&owner,mark,1,7,&words);
    assert_eq!(order,[Tier::Hot,Tier::Near,Tier::Far]);same(hit,&original);
    assert_eq!(far.met,1);
    let stamp=far.hot.stamps[home].as_ref().unwrap();
    assert!(Rc::ptr_eq(&stamp.identity,&original.identity));
    assert_eq!((far.hot.read(home).unwrap() & !(!0_u64<<PLACE)) as usize,first_cell);
    let (hit,order)=route(&mut far,&owner,mark,1,7,&words);
    assert_eq!(order,[Tier::Hot]);same(hit,&original);
    assert_eq!(far.met,1);

    // A genuine staged near occupant forces the near vacancy to differ from
    // the far vacancy. When all miss the original policy returns the near slot.
    let mut misses=RoutedWideTables::first_size().unwrap();
    misses.near.puts_stamp(home,hash ^ (1_u64<<PLACE),&original).unwrap();
    let (miss,order)=route(&mut misses,&owner,mark,1,7,&words);
    assert_eq!(order,[Tier::Hot,Tier::Near,Tier::Far]);
    assert_eq!(miss.unwrap().err(),Some((home+1)&1023));
    assert_eq!(misses.met,0);

    // Near/hot/far each use actual committed Windows row cells. Refusal of
    // the chosen cold table row occurs before any fallback-tier attempt.
    let chosen=home*WORD_BYTES;
    let native_row_page=chosen/far.hot.cells.page*far.hot.cells.page;
    let oldrow=far.hot.read(home).unwrap();
    withdraw(&mut far.hot.cells,native_row_page);
    let (cold,order)=route(&mut far,&owner,mark,1,7,&words);
    assert!(matches!(cold,Err(SpanError::Uncommitted)));assert_eq!(order,[Tier::Hot]);
    let pointer=far.hot.cells.base.as_ptr().wrapping_add(native_row_page);
    assert_eq!(unsafe{VirtualAlloc(pointer.cast(),far.hot.cells.page,COMMIT,READ_WRITE)},pointer.cast());
    far.hot.cells.with_range(home..home+1,|c|c[0].set(oldrow)).unwrap();

    let recovered=owner.with_live_wide(&original,|r|{
        let mut data=(0..r.len()).flat_map(|k|r.get(k).unwrap().to_le_bytes()).collect::<Vec<_>>();
        data.truncate(raw.len());data
    }).unwrap();
    assert_eq!(recovered,raw);
    let mut other=WideHeap::reserve(1<<19).unwrap();
    let foreign=placed(other.intern_big(&words).unwrap());
    assert_eq!(foreign.value.payload(),first_cell);
    let hdr_page=header_byte/owner.arena.page*owner.arena.page;
    withdraw(&mut owner.arena,hdr_page);
    far.hot.stamps[home]=None;
    let (unbound,order)=route(&mut far,&owner,mark,1,7,&words);
    assert!(matches!(unbound,Err(SpanError::UnboundRow)));assert_eq!(order,[Tier::Hot]);
    far.hot.stamps[home]=Some(foreign);
    let (wrong,order)=route(&mut far,&owner,mark,1,7,&words);
    assert!(matches!(wrong,Err(SpanError::WrongOwner)));assert_eq!(order,[Tier::Hot]);

    owner.retire_generation();
    // This generation test deliberately sets the prior native page back first;
    // the safe publisher still refuses holes inside its earlier high-water extent.
    let header_ptr=owner.arena.base.as_ptr().wrapping_add(hdr_page);
    assert_eq!(unsafe{VirtualAlloc(header_ptr.cast(),owner.arena.page,COMMIT,READ_WRITE)},header_ptr.cast());
    let new=placed(owner.intern_big(&words).unwrap());
    assert_eq!(new.value.payload(),first_cell);
    withdraw(&mut owner.arena,hdr_page);
    far.hot.stamps[home]=Some(original);
    let (stale,order)=route(&mut far,&owner,mark,1,7,&words);
    assert!(matches!(stale,Err(SpanError::Retired)));assert_eq!(order,[Tier::Hot]);

    // Explicit bounded threshold control, not a simulated native resize.
    let mut threshold=RoutedWideTables::first_size().unwrap();
    threshold.hot.taken=(1 << (threshold.hot.bits-1))-1;
    assert_eq!(threshold.hot.puts_stamp(home,hash,&new),Err(SpanError::TableLifecycle));
    assert_eq!(threshold.hot.read(home).unwrap(),0);

    drop(owner);assert_eq!(query(base).unwrap().state,FREE);
    std::fs::write(std::env::var_os("ROUTE_OUTPUT").unwrap(),recovered).unwrap();
    println!("native_machine_route bytes={} table_bits=10 measured_header_bytes=8 old_window_bytes={} row_bytes=8 near_only=true hot_only=true old_fallback_near=true far_promoted_once=true original_near_miss_preserved=true cold_row_no_fallback=true unbound_foreign_stale_before_header=true controlled_threshold_refused=true exact_source=true",
        raw.len(),CELLS_PER_WINDOW*WORD_BYTES);
}
