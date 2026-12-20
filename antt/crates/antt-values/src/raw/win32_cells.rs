// SPDX-License-Identifier: Apache-2.0

//! Windows backing for the evaluator's *single-owner* cell heap. Reserve a stable
//! address range; commit a readable, zero-initialized prefix before exposing it.
//! Never touch executable pages, a requested external address or another process.
use std::cell::Cell;
use std::ffi::c_void;
use std::ptr::{self, NonNull};

const MEM_COMMIT: u32 = 0x1000;
const MEM_RESERVE: u32 = 0x2000;
const MEM_RELEASE: u32 = 0x8000;
const PAGE_NOACCESS: u32 = 0x01;
const PAGE_READWRITE: u32 = 0x04;

#[link(name = "kernel32")]
unsafe extern "system" {
    fn VirtualAlloc(address: *mut c_void, bytes: usize, allocation: u32, protect: u32) -> *mut c_void;
    fn VirtualFree(address: *mut c_void, bytes: usize, action: u32) -> i32;
}

pub struct Cells {
    base: NonNull<Cell<u64>>,
    committed: Cell<usize>,
    capacity: usize,
}

// SAFETY: sole ownership may move; sharing the interior-mutable heap across threads is not supported.
unsafe impl Send for Cells {}

#[derive(Clone, Copy)]
pub struct Room<'h>(&'h [Cell<u64>]);

impl Cells {
    pub fn new(few: usize, most: usize) -> Option<Self> {
        assert!(few.is_power_of_two() && most.is_power_of_two() && most as u64 <= 1u64 << 32);
        if few > most { return None; }
        Self::with_capacity(few, most).or_else(|| {
            (few != most).then(|| Self::with_capacity(few, few)).flatten()
        })
    }

    fn with_capacity(few: usize, most: usize) -> Option<Self> {
        let bytes = most.checked_mul(size_of::<Cell<u64>>())?;
        if bytes > isize::MAX as usize { return None; }
        // SAFETY: fresh private reservation selected by the OS; cannot displace a mapping.
        let base = unsafe { VirtualAlloc(ptr::null_mut(), bytes, MEM_RESERVE, PAGE_NOACCESS) };
        let cells = Self { base: NonNull::new(base.cast())?, committed: Cell::new(0), capacity: most };
        // Failure drops just this reservation; never publish partially committed storage.
        cells.wider(few)?;
        Some(cells)
    }

    pub fn room(&self) -> Room<'_> {
        // SAFETY: only the prefix successfully committed by this owner is exposed; the
        // page-aligned address is stable, and every bit pattern is valid for Cell<u64>.
        Room(unsafe { std::slice::from_raw_parts(self.base.as_ptr(), self.committed.get()) })
    }

    pub fn wider(&self, need: usize) -> Option<Room<'_>> {
        if need > self.committed.get() {
            let wider = need.checked_next_power_of_two()?;
            if wider > self.capacity { return None; }
            let base = self.base.as_ptr().cast();
            let bytes = wider.checked_mul(size_of::<Cell<u64>>())?;
            // SAFETY: stays inside the single live reservation. Already committed
            // pages and all previously borrowed Cells remain intact. If Windows
            // refuses the commit (including a quota limit) do not publish the growth.
            let got = unsafe { VirtualAlloc(base, bytes, MEM_COMMIT, PAGE_READWRITE) };
            if got != base { return None; }
            self.committed.set(wider);
        }
        Some(self.room())
    }
}

impl Drop for Cells {
    fn drop(&mut self) {
        // SAFETY: original reservation base, zero size, last owner, no surviving Room.
        let ok = unsafe { VirtualFree(self.base.as_ptr().cast(), 0, MEM_RELEASE) };
        debug_assert_ne!(ok, 0);
    }
}

impl<'h> Room<'h> {
    #[inline(always)]
    pub fn at(self, place: usize) -> &'h Cell<u64> {
        &self.0[place & (self.0.len() - 1)]
    }
    #[inline(always)]
    pub fn all(self) -> &'h [Cell<u64>] { self.0 }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn grows_without_moving_a_borrow_and_zeroes_new_cells() {
        let c = Cells::new(1024, 1 << 17).unwrap();
        let first = c.room().at(11);
        let base = c.room().all().as_ptr();
        first.set(801);
        for n in [1025, 4095, 8193, 16385] {
            let old = c.room().all().len();
            let more = c.wider(n).unwrap();
            assert_eq!(more.all().len(), n.next_power_of_two());
            assert_eq!(more.all().as_ptr(), base);
            assert_eq!(more.at(11).get(), 801);
            assert!(more.all()[old..].iter().all(|x| x.get() == 0));
        }
        first.set(802);
        assert_eq!(c.room().at(11).get(), 802);
    }

    #[test]
    fn failed_or_overflow_growth_keeps_original_range_intact() {
        let c = Cells::new(8, 32).unwrap();
        let old = c.room(); old.at(usize::MAX).set(8);
        assert!(c.wider(33).is_none() && c.wider(usize::MAX).is_none());
        assert_eq!((c.room().all().len(), old.at(7).get()), (8, 8));
        assert!(Cells::new(32, 8).is_none());
        assert_eq!(c.wider(0).unwrap().all().len(), 8);
        assert_eq!(c.wider(32).unwrap().all().len(), 32);
    }

    #[test]
    fn owning_heap_moves_between_threads_after_borrows_end() {
        let cells = Cells::new(128, 1024).unwrap();
        cells.room().at(7).set(25);
        let cells = std::thread::spawn(move || { cells.wider(512).unwrap().at(7).set(99); cells }).join().unwrap();
        assert_eq!(cells.room().at(7).get(), 99);
    }

    #[cfg(target_pointer_width = "64")]
    #[test]
    fn kernel_confirms_reserved_tail_committed_prefix_and_full_release() {
        // x64 SDK layout for MEMORY_BASIC_INFORMATION. No process privileges or memory
        // reads from another allocation: VirtualQuery examines this process's mapping.
        #[repr(C)]
        struct Info {
            base: *mut c_void, allocation_base: *mut c_void, allocation_protect: u32, partition: u16,
            size: usize, state: u32, protect: u32, kind: u32,
        }
        #[link(name = "kernel32")]
        unsafe extern "system" { fn VirtualQuery(p: *const c_void, out: *mut Info, bytes: usize) -> usize; }
        fn query(p: *const c_void) -> Info {
            let mut out = std::mem::MaybeUninit::<Info>::uninit();
            // SAFETY: out has the SDK's x64 layout and is initialized by a successful call.
            let got = unsafe { VirtualQuery(p, out.as_mut_ptr(), size_of::<Info>()) };
            assert_eq!((size_of::<Info>(), got), (48, 48));
            unsafe { out.assume_init() }
        }
        let c = Cells::new(1024, 1 << 17).unwrap();
        let base = c.room().all().as_ptr().cast::<c_void>();
        let tail = base.wrapping_byte_add(256 * 1024);
        assert_eq!((query(base).state, query(base).protect), (MEM_COMMIT, PAGE_READWRITE));
        assert_eq!(query(tail).state, MEM_RESERVE);
        c.wider(1 << 16).unwrap();
        assert_eq!((query(tail).state, query(tail).protect), (MEM_COMMIT, PAGE_READWRITE));
        let freed = base.addr();
        drop(c);
        // A newly concurrent allocation reusing exactly this address could race an
        // outside observer; the CI process runs this bounded release test in isolation.
        assert_eq!(query(std::ptr::without_provenance(freed)).state, 0x10000); // MEM_FREE
    }
}
