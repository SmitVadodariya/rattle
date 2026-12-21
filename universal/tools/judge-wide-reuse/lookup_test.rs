// SPDX-License-Identifier: Apache-2.0
use super::*;
const DECOMMIT:u32=0x4000;
const FREE:u32=0x10000;
fn drop_page(a:&mut Arena, at:usize){
    let base=a.base.as_ptr().wrapping_add(at*WORD_BYTES);
    assert_eq!(base.addr()%a.page,0);
    assert_ne!(unsafe{VirtualFree(base.cast(),a.page,DECOMMIT)},0);
    assert_eq!(query(base.addr()).unwrap().state,RESERVE);
}
fn recommit(a:&mut Arena, at:usize){
    let ptr=a.base.as_ptr().wrapping_add(at*WORD_BYTES);
    assert_eq!(unsafe{VirtualAlloc(ptr.cast(),a.page,COMMIT,READ_WRITE)},ptr.cast());
}
fn first(res:InternedWide)->LiveWide{
    match res { InternedWide::Fresh(v)=>v, InternedWide::Reused(_)=>panic!("expected new storage") }
}
fn reused(res:InternedWide)->LiveWide{
    match res { InternedWide::Reused(v)=>v, InternedWide::Fresh(_)=>panic!("allocated for a duplicate") }
}
fn read(a:&WideHeap,v:&LiveWide)->Result<Vec<u64>,SpanError>{
    a.with_live_wide(v,|p|(0..p.len()).map(|i|p.get(i).unwrap()).collect())
}
// Comparison with the prior literal fold implementation, not a different hash.
fn old_wide_mix(words:&[u64])->u64{
    let (fours, rest)=words.as_chunks::<4>();
    let lanes=(fours.iter()).fold([0_u64;4],|h,w|[0,1,2,3].map(|k|(h[k].rotate_left(23)^w[k]).wrapping_mul(0x9E37_79B9_7F4A_7C15)));
    lanes.into_iter().chain(rest.iter().copied()).fold(0_u64,|h,w|(h.rotate_left(23)^w).wrapping_mul(0x9E37_79B9_7F4A_7C15))
}
#[test]
fn duplicate_is_exact_current_lease_not_a_hash_or_address_match(){
    let source=include_bytes!("fixture.bin");
    let words=source.chunks(8).map(|k|{let mut v=[0;8];v[..k.len()].copy_from_slice(k);u64::from_le_bytes(v)}).collect::<Vec<_>>();
    for n in 0..129 {
        assert_eq!(limbs_mixed(&words[..n],|v|*v),old_wide_mix(&words[..n]));
    }
    let n=words.len();
    let header=Header::new(Kind::Big,n,0);
    let hash=mix(old_wide_mix(&words),header.0);
    let hint=!0_u64 << 51;
    let row_mask=!0_u64 << PLACE;
    let key=hash&hint;
    let mut a=WideHeap::reserve(1<<19).unwrap();
    let mut b=WideHeap::reserve(1<<19).unwrap();
    let a_base=a.arena.base.as_ptr().addr();
    let b_base=b.arena.base.as_ptr().addr();
    let a0=first(a.intern_big(&words).unwrap());
    let b0=first(b.intern_big(&words).unwrap());
    let state=(a.top,a.arena.committed,a.index.len());
    let a1=reused(a.intern_big(&words).unwrap());
    assert!(Rc::ptr_eq(&a0.identity,&a1.identity));
    let mut trailing=words.clone();trailing.extend([0;8]);
    let a2=reused(a.intern_big(&trailing).unwrap());
    assert!(Rc::ptr_eq(&a0.identity,&a2.identity));
    assert_eq!((a.top,a.arena.committed,a.index.len()),state);
    assert_eq!(a.index.get(&key).unwrap().len(),1);

    // An index hint is untrusted: make it match deliberately without searching
    // for a collision. The same-length, actual, different payload must refuse.
    let mut unequal=words.clone();
    unequal.rotate_left(11);
    assert_ne!(unequal,words);
    assert_ne!(*unequal.last().unwrap(),0);
    let distinct=first(a.intern_big(&unequal).unwrap());
    assert!(!Rc::ptr_eq(&distinct.identity,&a0.identity));
    let offered=IndexedWide{row:(hash&row_mask)|distinct.value.payload() as u64,live:distinct.clone()};
    assert!(matching_row_hint(offered.row,hint,hash));
    assert_eq!(offered.live.header.0,header.0);
    assert!(!a.indexed_same(&offered,hash,header,&words).unwrap());
    let wrong_offset=IndexedWide{row:(hash&row_mask)|((distinct.value.payload()+1) as u64),live:distinct.clone()};
    assert_eq!(a.indexed_same(&wrong_offset,hash,header,&words),Err(SpanError::Publication));

    // Store-level wrong owner rejection is before any attempt to borrow
    // a header/payload, even with the same row's numeric payload offset.
    assert_eq!(a0.value.payload(),b0.value.payload());
    b.index.get_mut(&key).unwrap()[0].live=a0.clone();
    drop_page(&mut b.arena,0);
    assert!(matches!(b.intern_big(&words),Err(SpanError::WrongOwner)));
    assert_eq!(query(b_base).unwrap().state,RESERVE);
    drop(b);
    assert_eq!(query(b_base).unwrap().state,FREE);

    let first_cell=a0.value.payload();
    let page=a.arena.page/WORD_BYTES;
    let gap=page*3;
    let end_gap=gap+page;
    let no_growth=(a.top,a.arena.committed,a.index.len());
    drop_page(&mut a.arena,gap);
    assert!(matches!(a.intern_big(&words),Err(SpanError::Uncommitted)));
    assert_eq!((a.top,a.arena.committed,a.index.len()),no_growth,"bad candidate was not hidden by a fresh append");
    recommit(&mut a.arena,gap);
    a.arena.with_range(gap..end_gap,|w|w.iter().zip(&words[gap-first_cell..end_gap-first_cell]).for_each(|(a,v)|a.set(*v))).unwrap();
    let again=reused(a.intern_big(&words).unwrap());
    assert!(Rc::ptr_eq(&again.identity,&a0.identity));

    a.retire_generation();
    let live=first(a.intern_big(&words).unwrap());
    assert_eq!(live.value.payload(),first_cell);
    assert!(!Rc::ptr_eq(&live.identity,&a0.identity));
    let cold=(a.top,a.arena.committed,a.index.len());
    let actual=read(&a,&live).unwrap();
    assert_eq!(actual,words);
    a.index.get_mut(&key).unwrap()[0].live=a0;
    drop_page(&mut a.arena,0);
    assert!(matches!(a.intern_big(&words),Err(SpanError::Retired)));
    assert_eq!((a.top,a.arena.committed,a.index.len()),cold);
    assert_eq!(query(a_base).unwrap().state,RESERVE);
    drop(a);
    assert_eq!(query(a_base).unwrap().state,FREE);

    let mut bytes=actual.iter().flat_map(|w|w.to_le_bytes()).collect::<Vec<_>>();
    bytes.truncate(source.len());
    assert_eq!(bytes,source);
    std::fs::write(std::env::var_os("NATIVE_REUSE_OUTPUT").unwrap(),bytes).unwrap();
    println!("native_wide_reuse source_bytes={} limbs={n} actual_hash_fold_legacy_parity=129 exact_lease_reused=true zero_trim_duplicate=true reuse_without_growth=true matched_hint_unequal_payload_rejected=true mismatched_row_offset_rejected=true foreign_index_rejected_before_cold_read=true stale_reused_offset_rejected_before_cold_read=true native_hole_refusal_no_fresh_fallback=true same_identity_after_recovery=true two_native_owners_released=true",source.len());
}
