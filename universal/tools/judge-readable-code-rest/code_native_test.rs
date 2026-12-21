// SPDX-License-Identifier: Apache-2.0
use super::*;

fn input(name:&str)->Vec<u64> {
    let root=std::env::var_os("LINUX_CODE_INPUT").unwrap();
    let data=std::fs::read(std::path::Path::new(&root).join(name)).unwrap();
    assert_eq!(data.len()%8,0);
    data.chunks_exact(8).map(|a|u64::from_le_bytes(a.try_into().unwrap())).collect()
}
fn export(name:&str, words:&[u64]) {
    let root=std::env::var_os("NATIVE_CODE_OUTPUT").unwrap();
    std::fs::write(std::path::Path::new(&root).join(name),
        words.iter().flat_map(|w|w.to_le_bytes()).collect::<Vec<_>>()).unwrap();
}
#[link(name="kernel32")]
unsafe extern "system" {
    fn VirtualProtect(at:*mut c_void,len:usize,new:u32,old:*mut u32)->i32;
}
fn protection(owner:&mut Arena, i:usize, change:u32)->u32 {
    let addr=owner.base.as_ptr().wrapping_add((i*WORD_BYTES/owner.page)*owner.page);
    let mut old=0;
    // Test-only fault placement: no live Rust view is held during the call.
    assert_ne!(unsafe{VirtualProtect(addr.cast(),owner.page,change,&mut old)},0);
    old
}
#[test]
fn exact_original_storage_restores_fixed_and_keeps_live_raw_borrows() {
    let before_input=input("code-before.bin");
    let meta=input("code-input-meta.bin");
    assert_eq!(meta.len(),6);
    let [used,charged,heap_end,capacity,target,closures]:[u64;6]=meta.try_into().unwrap();
    let used=used as usize;
    assert_eq!(before_input.len(),used);
    assert!(closures>1000 && used>=17408);
    let mut text=NativeCodeArena::load_observed(capacity as usize,&before_input,charged as usize,
        heap_end as usize,target as usize).unwrap();
    let before=text.cells.with_range(0..used,|raw|raw.iter().map(Cell::get).collect::<Vec<_>>()).unwrap();
    let probes=[1,(5..16384).find(|&i|before[i]!=0).unwrap(),(16384..used).find(|&i|before[i]!=0).unwrap()];
    let token=text.observation_token().unwrap();
    let target_value=text.read_observed_target(&token).unwrap();
    let mut heap=WideHeap::reserve(1<<19).unwrap();
    let pending=heap.prepare_big(&[0x17,0x11223344,0x98765,0xffff]).unwrap();
    assert_eq!(text.rest_code_readable(&heap,probes,|_,_,_| -> () { panic!("pending code rest") }),
        Err(SpanError::PendingRow));
    assert_eq!(text.read_observed_target(&token).unwrap(),target_value);
    let live=heap.publish_prepared(pending).unwrap();
    assert_eq!(protection(&mut text.cells,probes[2],NO_ACCESS),READ_WRITE);
    let cold=text.rest_code_readable(&heap,probes,|_,_,_| -> () { panic!("inaccessible code rest") });
    assert_eq!(protection(&mut text.cells,probes[2],READ_WRITE),NO_ACCESS);
    assert_eq!(cold,Err(SpanError::Protection));
    assert_eq!((text.cursor,text.charged,text.heap_end),(used,charged as usize,heap_end as usize));
    assert_eq!(text.read_observed_target(&token).unwrap(),target_value);
    let before_after_refusal=text.cells.with_range(0..used,|raw|raw.iter().map(Cell::get).collect::<Vec<_>>()).unwrap();
    assert_eq!(before_after_refusal,before);
    let commit=text.cells.committed;
    let old_gen=text.generation.clone();
    let (phase,checks,after)=heap.with_live_wide(&live,|old_heap| {
        let v=old_heap.get(1);
        let result=text.rest_code_readable(&heap,probes,|phase,raw,old| {
            let checks=std::array::from_fn::<_,3,_>(|i| {
                let same=std::ptr::from_ref(old[i].cell).addr()==old[i].address_before;
                assert!(same);
                [probes[i] as u64,old[i].value_before,old[i].cell.get(),u64::from(same)]
            });
            (phase,checks,raw.iter().map(Cell::get).collect::<Vec<_>>())
        }).unwrap();
        assert_eq!(old_heap.get(1),v);
        result
    }).unwrap();
    assert!(!Rc::ptr_eq(&old_gen,&text.generation));
    assert!(matches!(text.read_observed_target(&token),Err(SpanError::Retired)));
    assert!(matches!(text.observation_token(),Err(SpanError::UnboundRow)));
    assert_eq!(text.cells.committed,commit);
    for i in probes {
        let page=query(text.cells.base.as_ptr().addr()+i*WORD_BYTES).unwrap();
        assert_eq!((page.state,page.protect),(COMMIT,READ_WRITE));
    }
    let state=phase.into_iter().flatten().chain(checks.into_iter().flatten()).collect::<Vec<_>>();
    assert_eq!(text.cursor,crate::code::FIXED.len());
    assert_eq!(after[..5],crate::code::FIXED);
    assert_eq!(after[5..16384],before[5..16384]);
    assert!(after[16384..].iter().all(|&x|x==0));
    export("code-before.bin",&before);
    export("code-after.bin",&after);
    export("code-state.bin",&state);
    println!("native_code_rest real_linux_lowered_words={used} fixture_closures={closures} fixed_written_twice=true old_raw_cells_readable=true independent_heap_view_kept=true old_entry_stamp_invalid=true protected_and_pending_preflight_refused=true no_native_execution=true");
}
