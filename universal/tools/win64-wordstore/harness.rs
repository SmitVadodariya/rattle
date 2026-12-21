// SPDX-License-Identifier: Apache-2.0
// Non-shipping Windows integration probe. Upstream file sections are extracted
// from exact Git blobs. No changes to the official judge or trusted path.
#![cfg(all(target_os = "windows", target_arch = "x86_64"))]
#![allow(dead_code)]
use std::ffi::c_void;
use std::marker::PhantomData;
use std::sync::{Arc, Barrier, Mutex};
use std::sync::atomic::{AtomicU32, AtomicUsize, Ordering::{Relaxed, Release}};
use std::{mem::size_of, ptr};

include!("upstream.rs");

#[repr(C)]
#[derive(Default)]
struct Mbi {
    base: usize, alloc_base: usize, alloc_protect: u32, partition: u16,
    region: usize, state: u32, protect: u32, kind: u32,
}
const COMMIT:u32=0x1000;
const RESERVE:u32=0x2000;
const RELEASE:u32=0x8000;
const FREE:u32=0x10000;
#[link(name="kernel32")]
unsafe extern "system" {
    fn VirtualAlloc(at:*mut c_void, size:usize, typ:u32, prot:u32)->*mut c_void;
    fn VirtualQuery(at:*const c_void, info:*mut Mbi, n:usize)->usize;
    fn VirtualFree(at:*mut c_void, size:usize, typ:u32)->i32;
}
fn state(at:usize)->Mbi {
    let mut s=Mbi::default();
    assert_eq!(size_of::<Mbi>(),48);
    assert_eq!(unsafe{VirtualQuery(ptr::without_provenance(at), &mut s,size_of::<Mbi>())},size_of::<Mbi>());
    s
}
// Called by the genuine, locked Words::reach, never by random client offsets.
fn map(at:usize,n:usize)->Option<*mut u8> {
    assert!(at != 0 && n != 0 && at % 4096 == 0 && n % 4096==0);
    let p=unsafe{VirtualAlloc(ptr::without_provenance_mut(at),n,COMMIT,4)};
    if p.is_null(){return None}
    assert_eq!(p.addr(),at);
    Some(p.cast())
}
fn owned(first:usize,most:usize)->Words {
    assert!(first.is_power_of_two() && most.is_power_of_two() && first<most);
    let p=unsafe{VirtualAlloc(ptr::null_mut(),mapped(most),RESERVE,4)};
    assert!(!p.is_null());
    assert_eq!(state(p.addr()).state,RESERVE);
    if map(p.addr(),mapped(first)).is_none() {
        assert_ne!(unsafe {VirtualFree(p,0,RELEASE)},0);panic!("initial commit refused");
    }
    let low=first/4;
    Words{base:p.cast(),mask:AtomicUsize::new(first-1),most,low,next:Apart([AtomicUsize::new(low),AtomicUsize::new(8)]),asked:AtomicUsize::new(0),growing:Mutex::new(())}
}
impl Drop for Words { fn drop(&mut self){
    assert_ne!(unsafe{VirtualFree(self.base.cast(),0,RELEASE)},0);
}}
fn main() {
    let bytes=include_bytes!("judge-source.bin");
    let input:Vec<u32>=bytes.chunks(4).map(|b|{let mut v=[0;4];v[..b.len()].copy_from_slice(b);u32::from_le_bytes(v)}).collect();
    let first=1<<19usize;
    let most=1<<22usize;
    let w=owned(first,most);
    let base=w.base.addr();
    assert_eq!(state(base+mapped(first)-1).state,COMMIT);
    assert_eq!(state(base+mapped(first)).state,RESERVE);
    let mut owner=w.chunk(true,2).unwrap();
    let version=unsafe{w.push(&mut owner,&[input[0]],&[])} as usize;
    let anchor=w.get(version,1);
    let anchor_ptr=anchor.as_ptr().addr();
    let counter_pos=unsafe{w.push(&mut owner,&[0_u32],&[])} as usize;
    // Counter uses upstream Words::cell exclusively, never a plain reader.
    let counter=unsafe {w.cell(counter_pos)};
    let n=20usize;
    let start=Arc::new(Barrier::new(n));
    let step=input.len().div_ceil(n);
    let mut ordered=std::thread::scope(|scope| {
        let mut jobs=Vec::new();
        for (i,part) in input.chunks(step).enumerate() {
            let (w,start)=(&w,start.clone());
            jobs.push(scope.spawn(move||{
                start.wait();
                let mut c=w.chunk(false,part.len()+2).unwrap();
                let pos=unsafe{w.push(&mut c,&[i as u32,part.len() as u32],part)} as usize;
                assert_eq!(w.near(pos).word(0),i as u32);
                assert_eq!(w.near(pos).word(1),part.len() as u32);
                assert_eq!(w.get(pos+2,part.len()),part);
                counter.fetch_add(1,Relaxed);
                (i,pos,part.len())
            }));
        }
        jobs.into_iter().map(|t|t.join().unwrap()).collect::<Vec<_>>()
    });
    ordered.sort_unstable();
    assert_eq!(ordered.len(),n);
    let mut restored=Vec::new();
    for (i,pos,len) in ordered {
        assert_eq!(w.word(pos),i as u32);
        for v in w.get(pos+2,len) {restored.extend(v.to_le_bytes())}
    }
    restored.truncate(bytes.len());
    assert_eq!(&restored[..],&bytes[..]);
    let out=std::env::args_os().nth(1).unwrap();
    std::fs::write(out,&restored).unwrap();
    assert_eq!(counter.load(Relaxed),n as u32);
    assert_eq!(anchor.as_ptr().addr(),anchor_ptr);
    assert_eq!(*anchor.first().unwrap(),input[0]);
    let end=w.mask()+1;
    assert_eq!(end,1<<21);
    assert_eq!(state(base+mapped(end)-1).state,COMMIT);
    assert_eq!(state(base+mapped(end)).state,RESERVE);
    assert_eq!(state(base+mapped(end)-1).alloc_base,base);
    // A rejected bound must not publish a widened mask or expose another page.
    assert!(!w.reach(most+1));
    assert_eq!(w.mask()+1,end);
    assert_eq!(state(base+mapped(end)).state,RESERVE);
    assert_eq!(counter.load(Relaxed),n as u32);
    drop(w);
    assert_eq!(state(base).state,FREE);
    println!("win64_words input_bytes={} independent_shards={} native_workers={} atomic_total={} first_logical_words={} final_logical_words={} final_committed_bytes={} reservation_bytes={} final_guard_words={} beyond_frontier=RESERVE after_drop=FREE",bytes.len(),n,n,n,first,end,mapped(end),mapped(most),1<<14);
}
