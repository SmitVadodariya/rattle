// SPDX-License-Identifier: Apache-2.0

//! Fixed-size atomic indexing table for Windows. The whole slice is accessible
//! immediately, so the full commit must succeed before any reference is returned.
use std::alloc::Layout;
use std::ffi::c_void;
use std::ptr::{self, NonNull};
use std::sync::atomic::AtomicU64;

#[link(name = "kernel32")]
unsafe extern "system" {
    fn VirtualAlloc(address: *mut c_void, bytes: usize, allocation: u32, protect: u32) -> *mut c_void;
    fn VirtualFree(address: *mut c_void, bytes: usize, action: u32) -> i32;
}

/// # Safety
/// Every all-zero bit pattern is a valid live value, concurrent shared references
/// are safe, and releasing storage must not require running a destructor.
pub unsafe trait Atomic: Send + Sync {}
// SAFETY: AtomicU64 has these properties.
unsafe impl Atomic for AtomicU64 {}

pub struct Table<T> { ptr: NonNull<T>, len: usize }
// SAFETY: the region is shared only through references to thread-safe atomic items.
unsafe impl<T: Atomic> Send for Table<T> {}
unsafe impl<T: Atomic> Sync for Table<T> {}

pub fn zeroed<T: Atomic>(len: usize) -> Option<Table<T>> {
    let layout = Layout::array::<T>(len).ok()?;
    if layout.size() == 0 { return None; } // same as the POSIX zero-length mapping
    // SAFETY: no specified address, fresh private allocation, only data pages.
    let base = NonNull::new(unsafe { VirtualAlloc(ptr::null_mut(), layout.size(), 0x3000, 0x04) })?;
    let result = Table { ptr: base.cast(), len };
    // Windows aligns reservations, but don't assume it can honor an arbitrarily over-aligned type.
    (base.as_ptr().addr() % layout.align() == 0).then_some(result)
}

impl<T: Atomic> std::ops::Deref for Table<T> {
    type Target = [T];
    fn deref(&self) -> &[T] {
        // SAFETY: one committed aligned region of exactly the required accessible byte
        // count; zeroed initially and no reallocation while a reference may exist.
        unsafe { std::slice::from_raw_parts(self.ptr.as_ptr(), self.len) }
    }
}
impl<T> Drop for Table<T> {
    fn drop(&mut self) {
        // SAFETY: the original base for this live reservation; no remaining borrowers.
        let ok = unsafe { VirtualFree(self.ptr.as_ptr().cast(), 0, 0x8000) };
        debug_assert_ne!(ok, 0);
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::sync::{Arc, atomic::Ordering};
    #[test]
    fn zeroed_cells_are_stable_and_shared_atomic_updates_are_not_lost() {
        let table = Arc::new(zeroed::<AtomicU64>(8192).unwrap());
        assert!(table.iter().all(|c| c.load(Ordering::Relaxed) == 0));
        std::thread::scope(|s| {
            for id in 0..4 {
                let copy = Arc::clone(&table);
                s.spawn(move || {
                    for _ in 0..4096 { copy[0].fetch_add(1, Ordering::Relaxed); }
                    copy[8188+id].store(id as u64 + 1, Ordering::Relaxed);
                });
            }
        });
        assert_eq!(table[0].load(Ordering::Relaxed), 16384);
        assert_eq!(table[8191].load(Ordering::Relaxed), 4);
    }
    #[test]
    fn invalid_allocation_never_publishes_a_slice() {
        assert!(zeroed::<AtomicU64>(0).is_none());
        assert!(zeroed::<AtomicU64>(usize::MAX).is_none());
        assert!(zeroed::<AtomicU64>(1).is_some());
    }
}
