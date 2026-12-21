// SPDX-License-Identifier: Apache-2.0
use super::*;
use std::cell::Cell;

const DECOMMIT:u32=0x4000;
const FREE:u32=0x10000;

#[derive(Copy,Clone)]
struct PreparedStack<'h> {
    first:usize,
    end:usize,
    source:&'h [Cell<u64>],
}
impl<'h> PreparedStack<'h> {
    // Subranges may come only from this borrow, not an address on the full arena.
    // The actual tested Judge caller bodies below cannot create any wider view.
    fn range(self,wanted:Range<usize>)->&'h [Cell<u64>]{
        let wanted=cell_range(self.end,wanted).unwrap();
        assert!(wanted.start>=self.first);
        &self.source[(wanted.start-self.first)..(wanted.end-self.first)]
    }
}
struct Run<'h>(&'h [Cell<u64>]);
struct Machine<'h>{stack:PreparedStack<'h>,sp:usize}
include!("caller.inc");

#[test]
fn pinned_real_stack_callers_under_commit_and_interior_reserve(){
    let mut a=Arena::reserve(1<<18).unwrap();
    let addr=a.base.as_ptr().addr();
    let cells_per_page=a.page/WORD_BYTES;
    let first=cells_per_page-7;
    let source=include_bytes!("fixture.bin");
    let last=first+source.len();
    let wanted=first..last;
    assert_eq!(query(addr).unwrap().state,RESERVE);
    assert_eq!(a.with_range(first..last,|_|panic!("cold range entered caller")), Err::<(),_>(SpanError::Uncommitted));
    assert_eq!(a.with_range(a.capacity_cells()..a.capacity_cells(),|p|p.len()),Ok(0));
    assert_eq!(a.with_range(usize::MAX..usize::MAX,|_|()),Err(SpanError::Bound));
    assert_eq!(a.with_range(Range{start:last,end:first},|_|()),Err(SpanError::Bound));
    assert_eq!(a.with_range(0..a.capacity_cells()+1,|_|()),Err(SpanError::Bound));
    a.native_commit_through(last+1).unwrap();
    a.with_range(first-1..first,|c|c[0].set(0x1234)).unwrap();
    a.with_range(last..last+1,|c|c[0].set(0x5678)).unwrap();
    a.with_range(wanted.clone(),|cells| {
        assert!(cells.iter().all(|w|w.get()==0));
        cells.iter().zip(source).for_each(|(c,b)|c.set(u64::from(*b)));
    }).unwrap();
    let git_bytes=|v:&[Cell<u64>]|v.iter().map(|x|x.get() as u8).collect::<Vec<_>>();
    let read=|a:&Arena| a.with_range(wanted.clone(),|cells| {
        let m=Machine{sp:last,stack:PreparedStack{first,end:last,source:cells}};
        let from_stack=m.pushed(first);
        assert_eq!(from_stack.0.as_ptr().addr(),addr+first*WORD_BYTES);
        let sub=m.between(first+19,last-23);
        assert_eq!(sub.0.as_ptr().addr(),addr+(first+19)*WORD_BYTES);
        assert_eq!(git_bytes(sub.0),source[19..source.len()-23]);
        assert_eq!(m.between(last,last).0.len(),0);
        git_bytes(from_stack.0)
    });
    assert_eq!(read(&a).unwrap(),source);

    let gap=cells_per_page*3;
    let gap_end=gap+cells_per_page;
    let page_addr=a.base.as_ptr().wrapping_add(gap*WORD_BYTES);
    assert!(first<gap && gap_end<last);
    let before=a.committed;
    let arc=a.capacity_cells();
    // Test only: exclusive ownership remains, no previously borrowed Cells are live.
    assert_ne!(unsafe{VirtualFree(page_addr.cast(),a.page,DECOMMIT)},0);
    assert_eq!(query(page_addr.addr()).unwrap().state,RESERVE);
    assert_eq!(a.committed,before);
    assert_eq!(a.capacity_cells(),arc);
    assert_eq!(read(&a),Err(SpanError::Uncommitted));
    // Both neighbors remain independently available, so this also proves that
    // checking only the endpoints of one proposed large borrow would be wrong.
    assert_eq!(a.with_range(first..gap,git_bytes).unwrap(),source[..gap-first]);
    assert_eq!(a.with_range(gap_end..last,git_bytes).unwrap(),source[gap_end-first..]);
    // The deliberately removed test page is restored under exclusive ownership.
    assert_eq!(unsafe{VirtualAlloc(page_addr.cast(),a.page,COMMIT,READ_WRITE)},page_addr.cast());
    a.with_range(gap..gap_end,|p|{
        assert!(p.iter().all(|c|c.get()==0));
        p.iter().zip(&source[gap-first..gap_end-first]).for_each(|(c,b)|c.set(u64::from(*b)));
    }).unwrap();
    let restored=read(&a).unwrap();
    assert_eq!(restored,source);
    assert_eq!(a.with_range(first-1..first,|c|c[0].get()),Ok(0x1234));
    assert_eq!(a.with_range(last..last+1,|c|c[0].get()),Ok(0x5678));
    // The rest of the logical arena was never part of a borrowed slice.
    assert_eq!(query(addr+a.committed).unwrap().state,RESERVE);
    drop(a);
    assert_eq!(query(addr).unwrap().state,FREE);
    std::fs::write(std::env::var_os("RANGE_RECEIPT_OUTPUT").unwrap(),restored).unwrap();
    println!("bounded_stack source_bytes={} exact_tracked_callers=2 actual_first_cell={first} actual_last_exclusive={last} interior_reserved_first_cell={gap} interior_reserved_last_exclusive={gap_end} refusing_gap_before_borrow=true endpoints_still_accessible=true exact_reconstructed=true adjacent_cells_intact=true cold_tail_reserved=true final_owner_free=true empty_and_boundary_controls=4",source.len());
}
