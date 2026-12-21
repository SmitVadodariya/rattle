// SPDX-License-Identifier: Apache-2.0
// Non-shipping native Windows test. The imported algorithmic bodies are
// byte-pinned project source; this shell is not the full Terms or Judge.
#![cfg(all(windows, target_arch="x86_64", target_env="msvc"))]
#![allow(dead_code)]
use std::ffi::c_void;
use std::mem::size_of;
use std::ptr::{self, NonNull};
use std::sync::{Arc, Barrier, Mutex, RwLock, RwLockReadGuard};
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering::*};

include!("original.rs");

#[derive(Debug)]
enum Limit { Memory }
fn limit(what: Limit) -> ! { std::panic::panic_any(what) }

struct Terms {
    table:[Apart<RwLock<Arc<Rows>>>;DOORS],
    growing:Mutex<()>,
    taken:Apart<AtomicUsize>,
    pens: AtomicUsize,
}
#[derive(Default)]
struct Pen { reserved:usize, door:Option<usize> }
struct Builder<'a> { terms:&'a Terms, table:Option<RwLockReadGuard<'a,Arc<Rows>>>, pen:&'a mut Pen }

#[repr(C)]
#[derive(Default)]
struct Mbi {
    base:usize, allocation:usize, allocation_protect:u32, partition:u16,
    len:usize, state:u32, protect:u32, kind:u32,
}
const _:()=assert!(size_of::<Mbi>()==48);
const COMMIT:u32=0x1000;
const RESERVE:u32=0x2000;
const RELEASE:u32=0x8000;
const FREE:u32=0x10000;
const PRIVATE:u32=0x20000;
const READ_WRITE:u32=4;
const MAX_BYTES:usize=16<<20;
static CREATED:AtomicUsize=AtomicUsize::new(0);
static DROPPED:AtomicUsize=AtomicUsize::new(0);
#[link(name="kernel32")]
unsafe extern "system" {
    fn VirtualAlloc(at:*mut c_void, bytes:usize, kind:u32, protect:u32)->*mut c_void;
    fn VirtualFree(at:*mut c_void, size:usize, kind:u32)->i32;
    fn VirtualQuery(at:*const c_void, out:*mut Mbi, bytes:usize)->usize;
}
fn state(at:usize)->Mbi {
    let mut out=Mbi::default();
    // SAFETY: out is a writable native x64 MEMORY_BASIC_INFORMATION.
    assert_eq!(unsafe{VirtualQuery(ptr::without_provenance(at),&mut out,size_of::<Mbi>())},size_of::<Mbi>());
    out
}
// Candidate seam deliberately uses eager bounded commitment. Never returns a
// pointer to reserved-but-inaccessible storage as a Table slice.
fn map(at:usize,bytes:usize)->Option<*mut u8> {
    if at!=0||bytes==0||bytes>MAX_BYTES {return None}
    // SAFETY: a bounded private zeroed Windows allocation; no live reservation is replaced.
    let p=NonNull::new(unsafe{VirtualAlloc(ptr::null_mut(),bytes,COMMIT|RESERVE,READ_WRITE)})?;
    CREATED.fetch_add(1,Relaxed);
    Some(p.as_ptr().cast())
}
impl<T> Drop for Table<T> {
    fn drop(&mut self) {
        // SAFETY: last owner, no slice borrows remain; full reservation, not an interior release.
        if unsafe{VirtualFree(self.0.cast(),0,RELEASE)}==0 {std::process::abort()}
        DROPPED.fetch_add(1,Relaxed);
    }
}
impl Terms {
    fn shell()->Self {
        let first=Rows::new(8*BATCH).unwrap();
        Self{
            table:std::array::from_fn(|_|Apart(RwLock::new(first.clone()))),
            growing:Mutex::new(()),taken:Apart(AtomicUsize::new(0)),pens:AtomicUsize::new(0),
        }
    }
}
fn expected_hash(id:u32,b:u8)->u32 {
    // Encodes the real source byte into a row while spreading sequential IDs;
    // this is transport, neither a cryptographic primitive nor a proof input.
    id.wrapping_mul(0x9E3779B1) ^ (u32::from(b)<<24)
}
fn main(){
    let input=include_bytes!("door-fixture.bin");
    assert_eq!(CREATED.load(Relaxed),0);
    assert!(zeroed::<AtomicU64>(0).is_none());
    assert!(zeroed::<AtomicU64>(MAX_BYTES/8+1).is_none());
    assert!(zeroed::<AtomicU64>(usize::MAX).is_none());
    assert_eq!(CREATED.load(Relaxed),0);
    let terms=Terms::shell();
    let first=terms.table[0].0.read().unwrap().clone();
    let old_addr=first.rows.as_ptr().addr();
    assert!(first.rows.iter().all(|row|row.load(Acquire)==0));
    let (meta,tail)=(state(old_addr),state(old_addr+first.rows.len()*8-1));
    assert_eq!((meta.allocation,meta.state,meta.kind,meta.protect),(old_addr,COMMIT,PRIVATE,READ_WRITE));
    assert_eq!((tail.allocation,tail.state),(old_addr,COMMIT));

    let n=8usize;
    let start=Barrier::new(n);
    let (mut up,mut duplicates)=(0usize,0usize);
    std::thread::scope(|scope|{
        let mut handles=Vec::new();
        for worker in 0..n {
            let (t,bar)=(&terms,&start);
            handles.push(scope.spawn(move||{
                let mut pen=Pen::default();
                let (mut put,mut dup)=(0usize,0usize);
                bar.wait();
                for i in (worker..input.len()).step_by(n) {
                    let id=(i+1) as u32;
                    let hash=expected_hash(id,input[i]);
                    let mut b=Builder{terms:t,table:None,pen:&mut pen};
                    assert_eq!(b.publish(hash,|seen|seen==id,|_|id),id);
                    put+=1;
                    if i%11==0{
                        assert_eq!(b.publish(hash,|seen|seen==id,|_|panic!("duplicate constructed despite matching row")),id);
                        dup+=1;
                    }
                }
                (put,dup)
            }));
        }
        for h in handles{
            let (a,b)=h.join().unwrap();
            up+=a;duplicates+=b;
        }
    });
    let final_rows=terms.table[0].0.read().unwrap().clone();
    assert_eq!(up,input.len());
    assert_eq!(duplicates,input.len().div_ceil(11));
    assert_eq!(final_rows.rows.len(),65536);
    for table in &terms.table {
        assert!(Arc::ptr_eq(&table.0.read().unwrap(),&final_rows));
    }
    assert_eq!(CREATED.load(Relaxed),4);
    assert_eq!(DROPPED.load(Relaxed),2);
    assert_eq!(state(old_addr).state,COMMIT,"upstream's outstanding Arc still owns its old snapshot");
    assert!(first.rows.iter().any(|row|row.load(Acquire)!=0));
    drop(first);
    assert_eq!(state(old_addr).state,FREE,"first generation remained alive until last reader left");
    assert_eq!(DROPPED.load(Relaxed),3);
    let mut restored=vec![None;input.len()];
    let mut unique=0usize;
    for r in final_rows.rows.iter().map(|a|a.load(Acquire)).filter(|r|*r!=0){
        let id=r as u32;
        let i=(id as usize).checked_sub(1).unwrap();
        let hash=(r>>32) as u32;
        assert_eq!(hash,expected_hash(id,input[i]));
        let byte=((hash^id.wrapping_mul(0x9E3779B1))>>24) as u8;
        assert!(restored[i].replace(byte).is_none());
        unique+=1;
    }
    assert_eq!(unique,input.len());
    let restored=restored.into_iter().map(Option::unwrap).collect::<Vec<_>>();
    assert_eq!(restored,input);
    std::fs::write(std::env::args_os().nth(1).unwrap(),&restored).unwrap();
    let (new_addr,capacity,claimed)=(final_rows.rows.as_ptr().addr(),final_rows.rows.len(),terms.taken.0.load(Relaxed));
    assert_eq!(state(new_addr).state,COMMIT);
    drop(terms);
    assert_eq!(state(new_addr).state,COMMIT);
    drop(final_rows);
    assert_eq!(state(new_addr).state,FREE);
    assert_eq!(DROPPED.load(Relaxed),4);
    println!("native_rows real_source_bytes={} threads={n} unique_publications={unique} duplicate_hits={duplicates} generations=4 initial_rows=8192 final_rows={capacity} taken_or_reserved={claimed} doors={DOORS} old_snapshot_stable=true exact_restoration=true all_owners_released=true closed_invalid_requests=3",input.len());
}
