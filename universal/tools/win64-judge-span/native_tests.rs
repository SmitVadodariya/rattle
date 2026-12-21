// SPDX-License-Identifier: Apache-2.0
use super::*;
use std::marker::PhantomData;

include!("original_room.rs");
const READ_ONLY:u32=2;
const DECOMMIT:u32=0x4000;
const FREE:u32=0x10000;
#[link(name="kernel32")]
unsafe extern "system" {
    fn VirtualProtect(base:*mut c_void,len:usize,protect:u32,old:*mut u32)->i32;
}

fn change_one_owned_page(a:&mut Arena,offset:usize,new:u32){
    assert!(offset%a.page==0 && offset+a.page<=a.committed);
    let mut old=0;
    // Dedicated negative-test manipulation only. The exclusive borrow forbids
    // keeping a borrow over this native protection change.
    assert_ne!(unsafe{
        VirtualProtect(a.base.as_ptr().wrapping_add(offset).cast(),a.page,new,&mut old)
    },0);
}
fn restore_a_test_hole(a:&mut Arena,offset:usize) {
    let p=a.base.as_ptr().wrapping_add(offset);
    assert_eq!(unsafe{VirtualAlloc(p.cast(),a.page,COMMIT,READ_WRITE)},p.cast());
}

fn checked_original_room(a:&Arena)->Result<Room<'_>,SpanError>{
    a.checked(cell_bytes(0,a.logical+CELLS_PER_WINDOW)?)?;
    Ok(Room{base:a.base.as_ptr().cast(),mask:a.logical-1,of:PhantomData})
}
#[test]
fn actual_native_windows_spans_reject_guard_gaps_then_original_room_round_trips(){
    assert!(matches!(Arena::reserve(0),Err(SpanError::Geometry)));
    assert!(matches!(Arena::reserve(7),Err(SpanError::Geometry)));
    assert!(matches!(Arena::reserve(1usize<<(usize::BITS-1)),Err(SpanError::Overflow)));
    assert!(matches!(Arena::reserve(1usize<<24),Err(SpanError::Bound)));
    let logical=1024usize;
    let tail=logical-1;
    let mut a=Arena::reserve(logical).unwrap();
    let addr=a.base.as_ptr().addr();
    let info=query(addr).unwrap();
    assert_eq!(info.state,RESERVE);
    assert_eq!(info.allocation,addr);
    assert_eq!(a.with_window(tail,|_|panic!("cold reservation must not be borrowed")),Err::<(),_>(SpanError::Uncommitted));
    assert_eq!(a.with_window(logical,|_|()),Err(SpanError::Bound));
    assert_eq!(a.with_window(usize::MAX,|_|()),Err(SpanError::Bound));
    assert_eq!(a.native_commit_through(usize::MAX),Err(SpanError::Overflow));
    assert_eq!(a.native_commit_through(a.capacity/WORD_BYTES+1),Err(SpanError::Bound));
    a.native_commit_through(logical).unwrap();
    assert_eq!(query(addr).unwrap().state,COMMIT);
    assert_eq!(query(addr+a.committed).unwrap().state,RESERVE);
    assert_eq!(a.with_all(|p|p.iter().filter(|x|x.get()==0).count()).unwrap(),logical);
    assert_eq!(a.with_window(0,|_|panic!("committed prefix is shorter than a whole Window")),Err::<(),_>(SpanError::Uncommitted));
    a.native_commit_through(logical+CELLS_PER_WINDOW).unwrap();
    let frontier=a.committed;
    a.native_commit_through(logical).unwrap();
    assert_eq!(a.committed,frontier);
    let gap=2*a.page;
    assert!(gap<frontier);
    change_one_owned_page(&mut a,gap,READ_WRITE|GUARD);
    assert_eq!(a.with_window(tail,|_|panic!("guard must not be borrowed")),Err::<(),_>(SpanError::Guard));
    assert_eq!(query(addr+gap).unwrap().protect,READ_WRITE|GUARD,"guard was not consumed");
    change_one_owned_page(&mut a,gap,READ_ONLY);
    assert_eq!(a.with_window(tail,|_|()),Err(SpanError::Protection));
    change_one_owned_page(&mut a,gap,NO_ACCESS);
    assert_eq!(a.with_window(tail,|_|()),Err(SpanError::Protection));
    change_one_owned_page(&mut a,gap,READ_WRITE);
    // Create a real reserved hole after the already-published logical frontier,
    // proving that the checker does not treat high-water accounting as authority.
    assert_ne!(unsafe{VirtualFree(a.base.as_ptr().wrapping_add(gap).cast(),a.page,DECOMMIT)},0);
    assert_eq!(query(addr+gap).unwrap().state,RESERVE);
    assert_eq!(a.committed,frontier);
    assert_eq!(a.with_window(tail,|_|()),Err(SpanError::Uncommitted));
    restore_a_test_hole(&mut a,gap);

    let source=include_bytes!("fixture.bin");
    let recovered=a.with_window(tail,|w|{
        for (i,b) in source.iter().enumerate(){w[i].set(u64::from(*b))}
        assert_eq!(w.len(),CELLS_PER_WINDOW);
        let comparison=source.iter().enumerate().map(|(i,_)| w[i].get() as u8).collect::<Vec<_>>();
        assert_eq!(comparison,source);
        comparison
    }).unwrap();
    // The original eager-access Room grants copies and every possible Window.
    // A local proof for a single window is NOT enough to construct one. Only
    // this test validates the entire reservation before invoking original code.
    let room=checked_original_room(&a).unwrap();
    let orig=room.from(tail);
    assert_eq!(orig.len(),CELLS_PER_WINDOW);
    assert_eq!(room.place(orig),tail);
    assert_eq!(room.all().len(),logical);
    assert_eq!(room.at(tail).get(),u64::from(source[0]));
    assert!(orig.iter().zip(&recovered).all(|(c,b)|c.get()==u64::from(*b)));

    let other=Arena::reserve(logical).unwrap();
    let other_addr=other.base.as_ptr().addr();
    assert_ne!(other_addr,addr);
    assert_eq!(query(other_addr).unwrap().state,RESERVE);
    // Final original reference use above ends before either owner drops.
    drop(a);
    assert_eq!(query(addr).unwrap().state,FREE);
    assert_eq!(query(other_addr).unwrap().state,RESERVE);
    drop(other);
    assert_eq!(query(other_addr).unwrap().state,FREE);
    println!("checked_native_span source_bytes={} window_cells={} first={} frontier_bytes={} page_bytes={} guard_preserved=true reserved_gap_rejected=true noaccess_rejected=true readonly_rejected=true actual_original_room=true exact_source=true two_full_owner_releases=true",source.len(),CELLS_PER_WINDOW,tail,frontier,native_page().unwrap());
    std::fs::write(std::env::var_os("SPAN_OUTPUT").unwrap(),recovered).unwrap();
}
