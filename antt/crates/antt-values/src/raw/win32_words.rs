// SPDX-License-Identifier: Apache-2.0

//! The shared term arena reserves one range and commits before the caller publishes
//! a wider mask. The kernel enforces commit limits. All hints are for our own live
//! data ranges and are not substitutes for commit or bounds checking.
use std::cell::Cell;
use std::ffi::c_void;
use std::ops::Range;
use std::ptr;
use std::sync::OnceLock;

const MEM_COMMIT: u32=0x1000;
const MEM_RESERVE: u32=0x2000;
const MEM_RELEASE: u32=0x8000;
const PAGE_NOACCESS: u32=1;
const PAGE_READWRITE: u32=4;

#[repr(C)]
struct MemoryStatus { length:u32, load:u32, total_phys:u64, avail_phys:u64, total_commit:u64,
    avail_commit:u64, total_virtual:u64, avail_virtual:u64, extended:u64 }
#[repr(C)]
struct SystemInfo { arch:u32, page_size:u32, min:*mut c_void, max:*mut c_void,
    mask:usize, cpus:u32, cpu_type:u32, granule:u32, level:u16, revision:u16 }
#[repr(C)]
struct PageRange { at:*mut c_void, bytes:usize }

#[link(name="kernel32")]
unsafe extern "system" {
    fn VirtualAlloc(p:*mut c_void, n:usize, how:u32, protection:u32)->*mut c_void;
    fn VirtualFree(p:*mut c_void, n:usize, how:u32)->i32;
    fn VirtualUnlock(p:*mut c_void, n:usize)->i32;
    fn GetCurrentProcess()->*mut c_void;
    fn GlobalMemoryStatusEx(out:*mut MemoryStatus)->i32;
    fn GetSystemInfo(out:*mut SystemInfo);
    fn PrefetchVirtualMemory(process:*mut c_void, entries:usize, ranges:*const PageRange, flags:u32)->i32;
}

/// Conservative sizing hint for Session::new (not an authorization to allocate).
/// Every actual allocation still requires Win32 commit and its live job constraints.
pub fn address_space()->usize {
    let mut v=MemoryStatus { length:size_of::<MemoryStatus>() as u32, load:0, total_phys:0, avail_phys:0,
        total_commit:0, avail_commit:0, total_virtual:0, avail_virtual:0, extended:0 };
    // SAFETY: documented initialized size and writable structure.
    if unsafe { GlobalMemoryStatusEx(&mut v) } == 0 {return 0}
    usize::try_from(v.total_virtual.min(v.avail_commit)).unwrap_or(usize::MAX)
}

/// Allocate no executable pages and do not select an address. A refusal can be
/// retried with a smaller maximum or translated into the existing Memory limit.
pub(super) fn open(initial:usize,max:usize)->Option<*mut u8> {
    if initial==0 || initial>max || max>isize::MAX as usize { return None; }
    // SAFETY: reserving empty private address space, with OS-selected base.
    let start:*mut u8=unsafe {VirtualAlloc(ptr::null_mut(),max,MEM_RESERVE,PAGE_NOACCESS)}.cast();
    if start.is_null(){return None}
    if commit_prefix(start,initial) {Some(start)}
    else {
        // SAFETY: never published, still solely owned by this call.
        unsafe {close(start)};
        None
    }
}

/// The caller owns the one reservation, serialized at growth; bytes is no
/// greater than its reserved capacity. This never grants executable access.
pub(super) fn commit_prefix(start:*mut u8,bytes:usize)->bool {
    // SAFETY: callers only supply their own reservation. Old page contents are retained.
    !start.is_null() && bytes!=0 && unsafe { VirtualAlloc(start.cast(),bytes,MEM_COMMIT,PAGE_READWRITE) } == start.cast()
}

/// # Safety
/// Original reservation base and no surviving references.
pub(super) unsafe fn close(start:*mut u8) {
    // SAFETY: caller contract and explicit zero size for MEM_RELEASE.
    debug_assert!(!start.is_null());
    let ok=unsafe {VirtualFree(start.cast(),0,MEM_RELEASE)};
    debug_assert_ne!(ok,0);
}

fn page_size()->usize {
    static BYTES:OnceLock<usize>=OnceLock::new();
    *BYTES.get_or_init(|| {
        let mut info=std::mem::MaybeUninit::<SystemInfo>::uninit();
        // SAFETY: GetSystemInfo initializes the SDK-layout buffer and cannot fail.
        unsafe {GetSystemInfo(info.as_mut_ptr())};
        let n=unsafe {info.assume_init()}.page_size as usize;
        assert!(n.is_power_of_two()); n
    })
}

pub(super) fn pages(from:usize,to:usize)->Range<usize> {
    let page=page_size(); let low=from.checked_next_multiple_of(page).unwrap_or(to).min(to);
    low..(to/page*page).max(low)
}

/// Only advise the OS about residency; committed storage stays valid for any live
/// borrow. Never irrevocably decommit it and then hope a replacement commit succeeds.
fn trim(ptr:*mut u8,bytes:usize) {
    if bytes!=0 {
        // SAFETY: internally supplied complete pages in this process's own live arena.
        // This arena never locks pages. On unlocked pages Win32 drops residency
        // and reports ERROR_NOT_LOCKED; this best-effort hint is not a memory limit.
        unsafe {VirtualUnlock(ptr.cast(),bytes)};
    }
}

/// # Safety
/// All bytes in whole lie in the exclusively owned, discarded part of a real
/// Words chunk; no references to that part will be accessed during this call.
pub(super) unsafe fn trim_words(base:*mut u8,whole:Range<usize>) {
    if whole.is_empty(){return}
    let p=base.with_addr(whole.start);
    // SAFETY: complete exclusive interior pages; no surrounding word is modified.
    unsafe {ptr::write_bytes(p,0,whole.len())};
    trim(p,whole.len());
}

/// The address space that backs a borrowed slice is already committed; the
/// call merely requests advance residency, like the existing optional Unix hint.
pub fn commit(words:&[Cell<u64>]) {
    if words.is_empty(){return}
    let all=words.as_ptr_range(); let whole=pages(all.start.addr(),all.end.addr());
    if whole.is_empty(){return}
    let range=PageRange{at:all.start.with_addr(whole.start).cast_mut().cast(), bytes:whole.len()};
    // SAFETY: one valid range belonging to this process; speculative and non-mutating.
    unsafe {PrefetchVirtualMemory(GetCurrentProcess(),1,&range,0)};
}

/// Preserve exact zero semantics for all requested cells and trim whole
/// interior pages from the working set. The reservation/commit charge survives
/// until Drop; trimming is NOT a refund of Windows commit quota.
pub fn release(words:&[Cell<u64>]) {
    if words.is_empty(){return}
    for w in words {w.set(0)}
    let all=words.as_ptr_range();let whole=pages(all.start.addr(),all.end.addr());
    if !whole.is_empty(){trim(all.start.with_addr(whole.start).cast_mut().cast(),whole.len());}
}
