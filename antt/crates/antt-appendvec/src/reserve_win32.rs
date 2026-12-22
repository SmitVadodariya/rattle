// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! Private Windows virtual reservation backend. Only commits new pages; never
//! decommits or changes already-published reader-visible spans.

use std::ffi::c_void;
use std::ptr::{self, NonNull};

use super::ReserveError;

const MEM_COMMIT: u32 = 0x1000;
const MEM_RESERVE: u32 = 0x2000;
const MEM_RELEASE: u32 = 0x8000;
const PAGE_NOACCESS: u32 = 0x01;
const PAGE_READWRITE: u32 = 0x04;
const ERROR_INVALID_ADDRESS: i32 = 487;

#[repr(C)]
struct SystemInfo {
    architecture_union: u32,
    page_size: u32,
    minimum_address: *mut c_void,
    maximum_address: *mut c_void,
    processor_mask: usize,
    processors: u32,
    processor_type: u32,
    allocation_granularity: u32,
    processor_level: u16,
    processor_revision: u16,
}

#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetSystemInfo(info: *mut SystemInfo);
    fn VirtualAlloc(address: *mut c_void, bytes: usize, kind: u32, protection: u32) -> *mut c_void;
    fn VirtualFree(address: *mut c_void, bytes: usize, kind: u32) -> i32;
}

pub(super) fn page_size() -> usize {
    // SAFETY: the C struct contains only numbers/pointers, all valid when zero.
    let mut info: SystemInfo = unsafe { std::mem::zeroed() };
    // SAFETY: info is correctly sized and exclusively writable.
    unsafe { GetSystemInfo(&mut info) };
    let size = info.page_size as usize;
    assert!(size.is_power_of_two(), "invalid native page geometry");
    assert_eq!(info.allocation_granularity as usize % size, 0);
    size
}

pub(super) fn reserve(bytes: usize) -> Result<NonNull<u8>, ReserveError> {
    // SAFETY: kernel chooses the address for a fresh private reservation; NULL
    // indicates failure. No pages are writable until the owner commits them.
    let p = unsafe { VirtualAlloc(ptr::null_mut(), bytes, MEM_RESERVE, PAGE_NOACCESS) };
    NonNull::new(p.cast()).ok_or_else(|| ReserveError::Refused {
        bytes,
        errno: last_error(),
    })
}

/// # Safety
/// `start` belongs to the caller's live reservation and [have, want) is an
/// increasing, page-aligned range inside it which no reader can have observed.
pub(super) unsafe fn commit(start: NonNull<u8>, have: usize, want: usize) -> Result<(), i32> {
    // SAFETY: the caller supplies an owned and bounded address and span.
    let target = unsafe { start.as_ptr().add(have).cast() };
    // SAFETY: the whole span is within an existing reservation and begins on
    // a page boundary; calling MEM_COMMIT cannot grant reader publication itself.
    let p = unsafe { VirtualAlloc(target, want - have, MEM_COMMIT, PAGE_READWRITE) };
    if p == target {
        Ok(())
    } else if p.is_null() {
        Err(last_error())
    } else {
        // A conforming Win32 commit returns the requested page-aligned base.
        // Never advance the writer frontier on an anomalous return value.
        Err(ERROR_INVALID_ADDRESS)
    }
}

/// # Safety
/// `start` must be the original base of an owned live reservation, with no
/// remaining callers/borrows. This is its one release.
pub(super) unsafe fn release(start: NonNull<u8>) {
    // SAFETY: VirtualFree with MEM_RELEASE requires the exact base and size 0.
    let result = unsafe { VirtualFree(start.as_ptr().cast(), 0, MEM_RELEASE) };
    debug_assert_ne!(result, 0, "virtual release failed: {}", last_error());
}

fn last_error() -> i32 {
    std::io::Error::last_os_error()
        .raw_os_error()
        .unwrap_or(ERROR_INVALID_ADDRESS)
}

#[cfg(all(test, target_pointer_width = "64"))]
mod tests {
    use super::*;
    use crate::reserve::{CHUNK, Region};
    use std::mem::size_of;

    #[repr(C)]
    struct BasicInfo64 {
        base_address: *mut c_void,
        allocation_base: *mut c_void,
        allocation_protect: u32,
        partition_id_and_padding: u32,
        region_size: usize,
        state: u32,
        protection: u32,
        kind: u32,
    }

    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn VirtualQuery(address: *const c_void, info: *mut BasicInfo64, bytes: usize) -> usize;
    }

    fn query(p: *const u8) -> BasicInfo64 {
        // SAFETY: initialized C-layout output; all zero pointer fields valid.
        let mut info: BasicInfo64 = unsafe { std::mem::zeroed() };
        // SAFETY: this observation queries an address without dereferencing it and
        // can write the complete 64-bit C output to the valid local.
        let n = unsafe { VirtualQuery(p.cast(), &mut info, size_of::<BasicInfo64>()) };
        assert_eq!(n, size_of::<BasicInfo64>());
        info
    }

    #[test]
    fn native_reserve_has_real_page_states_and_keeps_the_first_byte() {
        let page = page_size();
        let size = CHUNK + 2 * page;
        let region = Region::reserve(size, 8).expect("native reservation");
        let first = region.start().as_ptr();
        let next = first.wrapping_add(CHUNK);
        let original = query(first).state;
        let original_next = query(next).state;
        assert_eq!((original, original_next), (MEM_RESERVE, MEM_RESERVE));
        region.ensure_writable(1).expect("commit first span");
        let one = query(first);
        let still_reserved = query(next).state;
        assert_eq!((one.state, one.protection), (MEM_COMMIT, PAGE_READWRITE));
        assert_eq!(one.allocation_base, first.cast());
        assert_eq!(still_reserved, MEM_RESERVE);
        // SAFETY: first now points to an exclusively owned, committed page.
        unsafe { first.write(0xA5) };
        region
            .ensure_writable(CHUNK + 1)
            .expect("commit adjacent span");
        let two = query(next);
        assert_eq!((two.state, two.protection), (MEM_COMMIT, PAGE_READWRITE));
        assert_eq!(two.allocation_base, first.cast());
        // SAFETY: the previous page stayed committed and no other writer exists;
        // the new anonymous page is initialized to zero by the OS.
        let (retained, fresh) = unsafe { (first.read(), next.read()) };
        assert_eq!((retained, fresh), (0xA5, 0));
        drop(region);
        let released = query(first).state;
        assert_eq!(released, 0x10000); // MEM_FREE
        println!(
            "native VM: bytes={size} page={page} first_initial={original:#x} \
             second_initial={original_next:#x} first_committed={:#x} \
             second_after_first={still_reserved:#x} second_committed={:#x} \
             retained={retained:#x} fresh={fresh:#x} released={released:#x}",
            one.state, two.state
        );
    }
}
