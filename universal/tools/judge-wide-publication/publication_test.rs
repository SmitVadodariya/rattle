// SPDX-License-Identifier: Apache-2.0
use super::*;
const DECOMMIT:u32=0x4000;
const FREE:u32=0x10000;

fn uncommit_page(store:&mut WideHeap,start:usize) {
    let a=&mut store.arena;
    let offset=start*WORD_BYTES;
    assert!(offset%a.page==0 && offset+a.page<=a.committed);
    let ptr=a.base.as_ptr().wrapping_add(offset);
    // Test-only, exclusive: no active borrow can span this call.
    assert_ne!(unsafe{VirtualFree(ptr.cast(),a.page,DECOMMIT)},0);
    assert_eq!(query(ptr.addr()).unwrap().state,RESERVE);
}
fn restore_page(store:&mut WideHeap,start:usize){
    let a=&mut store.arena;
    let ptr=a.base.as_ptr().wrapping_add(start*WORD_BYTES);
    assert_eq!(unsafe{VirtualAlloc(ptr.cast(),a.page,COMMIT,READ_WRITE)},ptr.cast());
}
fn inspect(store:&WideHeap,live:&LiveWide)->Result<Vec<u64>,SpanError>{
    store.with_live_wide(live,|w|(0..w.len()).map(|i|w.get(i).unwrap()).collect())
}

#[test]
fn actual_fresh_tail_mints_and_revokes_native_wide_capabilities(){
    let f=include_bytes!("fixture.bin");
    let limb=|bytes:&[u8]|bytes.chunks(8).map(|w|{
        let mut buf=[0;8];buf[..w.len()].copy_from_slice(w);u64::from_le_bytes(buf)
    }).collect::<Vec<_>>();
    let words=limb(f);
    assert_ne!(words.last().copied().unwrap(),0);
    let mut with_zeros=words.clone();with_zeros.extend([0;8]);

    // Rejected publication leaves prior logical state and OS page state intact.
    let mut small=WideHeap::reserve(256).unwrap();
    let small_base=small.arena.base.as_ptr().addr();
    assert!(matches!(small.publish_big(&with_zeros),Err(SpanError::Bound)));
    assert!(matches!(small.publish_big(&[17]),Err(SpanError::Header)));
    assert_eq!((small.top,small.arena.committed),(0,0));
    assert_eq!(query(small_base).unwrap().state,RESERVE);
    drop(small);
    assert_eq!(query(small_base).unwrap().state,FREE);

    let mut a=WideHeap::reserve(1<<19).unwrap();
    let mut b=WideHeap::reserve(1<<19).unwrap();
    let bases=(a.arena.base.as_ptr().addr(),b.arena.base.as_ptr().addr());
    assert_ne!(bases.0,bases.1);
    let keep=a.publish_big(&with_zeros).unwrap();
    let also=b.publish_big(&with_zeros).unwrap();
    assert_eq!(keep.value.payload(),2);
    assert_eq!(keep.value.payload(),also.value.payload());
    assert_eq!(keep.end,words.len()+2);
    assert_eq!(a.top,keep.end);
    assert_eq!(a.arena.with_range(0..2,|s|[s[0].get(),s[1].get()]).unwrap(),[0,keep.header.0]);
    assert_eq!(inspect(&a,&keep).unwrap(),words);
    assert_eq!(inspect(&b,&also).unwrap(),words);

    uncommit_page(&mut b,0);
    assert_eq!(inspect(&b,&keep),Err(SpanError::WrongOwner),"wrong owner checked before accessing cold header");
    assert_eq!(inspect(&b,&also),Err(SpanError::Uncommitted));
    drop(b);
    assert_eq!(query(bases.1).unwrap().state,FREE);
    assert_eq!(inspect(&a,&also),Err(SpanError::Retired),"dropped owner cannot be resurrected");

    let per_page=a.arena.page/WORD_BYTES;
    let gap=3*per_page;
    let end_gap=gap+per_page;
    let first=keep.value.payload();
    assert!(first<gap && end_gap<keep.end);
    uncommit_page(&mut a,gap);
    assert_eq!(inspect(&a,&keep),Err(SpanError::Uncommitted),"valid capability does not override native hole");
    assert_eq!(a.arena.with_range(first..gap,|p|p[p.len()-1].get()).unwrap(),words[gap-first-1]);
    assert_eq!(a.arena.with_range(end_gap..keep.end,|p|p[0].get()).unwrap(),words[end_gap-first]);
    restore_page(&mut a,gap);
    a.arena.with_range(gap..end_gap,|p|p.iter().zip(&words[gap-first..end_gap-first]).for_each(|(c,w)|c.set(*w))).unwrap();
    assert_eq!(inspect(&a,&keep).unwrap(),words);

    // Even a different structurally valid Big header cannot widen/shrink a minted extent.
    let other=Header::new(Kind::Big,words.len()-1,0);
    a.arena.with_range(1..2,|x|x[0].set(other.0)).unwrap();
    assert_eq!(inspect(&a,&keep),Err(SpanError::Header));
    a.arena.with_range(1..2,|x|x[0].set(keep.header.0)).unwrap();
    let next=a.publish_big(&with_zeros).unwrap();
    assert_eq!(next.value.payload(),keep.end+2);
    assert_eq!(inspect(&a,&next).unwrap(),words);
    assert_eq!(inspect(&a,&keep).unwrap(),words);

    a.retire_generation();
    assert_eq!(query(bases.0).unwrap().state,COMMIT,"logical retire does not decommit");
    let republished=a.publish_big(&with_zeros).unwrap();
    assert_eq!(republished.value.payload(),keep.value.payload(),"actual equal native offset reused");
    let recovered=inspect(&a,&republished).unwrap();
    assert_eq!(recovered,words);
    assert_eq!(inspect(&a,&keep),Err(SpanError::Retired));
    assert_eq!(inspect(&a,&next),Err(SpanError::Retired));
    uncommit_page(&mut a,0);
    assert_eq!(inspect(&a,&keep),Err(SpanError::Retired),"generation checked before requesting a cold header");
    assert_eq!(inspect(&a,&republished),Err(SpanError::Uncommitted));

    drop(a);
    assert_eq!(query(bases.0).unwrap().state,FREE);
    let mut bytes=recovered.iter().flat_map(|w|w.to_le_bytes()).collect::<Vec<_>>();
    bytes.truncate(f.len());assert_eq!(bytes,f);
    std::fs::write(std::env::var_os("PUBLICATION_OUTPUT").unwrap(),bytes).unwrap();
    println!("native_big_owner source_bytes={} canonical_limbs={} first_index={first} opaque_publish=true distinct_owner_reject_before_read=true dropped_owner_reject=true stale_at_reused_offset=true stale_reject_before_read=true changed_valid_header_rejected=true hole_rejected_at_cells={gap}..{end_gap} side_ranges_preserved=true failed_publication_state_unchanged=true released_owned_allocations=3",
        f.len(),words.len());
}
