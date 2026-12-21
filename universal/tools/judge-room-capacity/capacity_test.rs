// SPDX-License-Identifier: Apache-2.0
use super::*;
use std::marker::PhantomData;
include!("original_geometry.rs");
include!("original_room.rs");

struct Cells(Arena);
impl Cells{
    // Test-only native backing for the exact original six Memory::new requests.
    fn new(words:usize)->Option<Self>{Arena::reserve(words).ok().map(Self)}
}
fn entire_original_room(a:&Arena)->Room<'_>{
    a.checked(cell_bytes(0,a.capacity_cells()+CELLS_PER_WINDOW).unwrap()).unwrap();
    Room{base:a.base.as_ptr().cast(),mask:a.capacity_cells()-1,of:PhantomData}
}

#[test]
fn real_six_arena_numeric_layout_and_heap_terminal_marker(){
    let plan=1usize<<19;
    let mut m=Memory::new(plan).unwrap();
    let heap_addr=m.heap.0.base.as_ptr().addr();
    let expected=[524288,262144,131072,65536,65536,65536];
    let before=[&m.heap,&m.stack,&m.code,&m.rows[0],&m.rows[1],&m.rows[2]];
    let mut addrs=Vec::new();
    for (cells,len) in before.into_iter().zip(expected){
        let a=&cells.0;
        let addr=a.base.as_ptr().addr();
        assert_eq!(a.capacity_cells(),len,"real original Memory::new layout changed");
        assert_eq!(a.committed,0);
        assert_eq!(query(addr).unwrap().state,RESERVE);
        assert!(!addrs.contains(&addr));
        addrs.push(addr);
        assert_eq!(a.with_all(|_|panic!("metadata did not permit a borrow")),Err::<(),_>(SpanError::Uncommitted));
    }

    let heap=&mut m.heap.0;
    let (index,value)=initial_heap_marker(heap.capacity_cells());
    assert_eq!(index,524286);
    assert_eq!(value,0x0007_fff0_0007_fffe);
    heap.native_commit_through(CELLS_PER_WINDOW).unwrap();
    assert_eq!(heap.with_window(index,|_|panic!("prefix cannot expose a terminal sentinel")),Err::<(),_>(SpanError::Uncommitted));
    heap.native_commit_through(index+CELLS_PER_WINDOW).unwrap();
    heap.with_window(index,|window|{
        assert_eq!(window[0].get(),0);
        window[0].set(value);
    }).unwrap();
    let room=entire_original_room(heap);
    assert_eq!(room.len(),524288);
    assert_eq!(room.at(index).get(),value);
    let heap_commit=heap.committed;

    let [near,far,hot]=&mut m.rows;
    let mut scratch_prefixes=0;
    for cells in [&mut m.stack,&mut m.code,near,far,hot]{
        let a=&mut cells.0;
        let addr=a.base.as_ptr().addr();
        a.native_commit_through(CELLS_PER_WINDOW).unwrap();
        assert_eq!(a.committed,CELLS_PER_WINDOW*WORD_BYTES);
        assert_eq!(query(addr+a.committed).unwrap().state,RESERVE);
        assert_eq!(a.with_window(0,|w|w.iter().filter(|c|c.get()==0).count()),Ok(CELLS_PER_WINDOW));
        // Even when the logical row area fits in 65,536 cells, its tail window must not be returned.
        assert_eq!(a.with_window(a.capacity_cells()-1,|_|()),Err(SpanError::Uncommitted));
        scratch_prefixes+=1;
    }
    assert_eq!(scratch_prefixes,5);
    assert_eq!(query(heap_addr).unwrap().state,COMMIT);
    drop(m);
    for addr in addrs { assert_eq!(query(addr).unwrap().state,0x10000); }
    println!("numeric_room_capacity areas=6 original_requested_cells={expected:?} cold_numeric_no_borrow=true terminal_index={index} terminal_marker={value:016x} heap_commit_bytes={heap_commit} bounded_scratch_prefixes={scratch_prefixes} original_room_readover=true six_native_owners_released=true");
}
