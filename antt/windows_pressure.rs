// SPDX-License-Identifier: Apache-2.0
//! Shared only by the 64-bit Windows workspace tests for values and judge.
use super::*;
use std::ffi::c_void;

#[repr(C)]
struct Info {
    base: *mut c_void,
    allocation: *mut c_void,
    protection: u32,
    partition: u16,
    region: usize,
    state: u32,
    protect: u32,
    kind: u32,
}

#[link(name = "kernel32")]
unsafe extern "system" {
    fn VirtualQuery(address: *const c_void, info: *mut Info, size: usize) -> usize;
}

pub(super) fn state(address: usize) -> u32 {
    let mut info = std::mem::MaybeUninit::<Info>::uninit();
    assert_eq!(size_of::<Info>(), 48);
    // SAFETY: VirtualQuery inspects the address numerically. The output buffer
    // is writable for the given length. Only read state after a complete reply.
    unsafe {
        let n = VirtualQuery(std::ptr::without_provenance(address), info.as_mut_ptr(), 48);
        assert_eq!(n, 48);
        info.assume_init().state
    }
}

const COMMITTED: u32 = 0x1000;
const FREE: u32 = 0x10000;
const N: usize = 1 << 23;

#[test]
fn borrowed_zeroing_and_owner_reclamation() {
    assert!(zeroed::<AtomicU64>(usize::MAX).is_none());
    for round in 1..=6 {
        let owner = super::pressure_cells(N);
        let cells = owner.room().all();
        assert_eq!(cells.len(), N);
        let base = cells.as_ptr().addr();
        let last = base + (N - 1) * 8;
        let table = zeroed::<AtomicU64>(N / 2).unwrap();
        let other = table.as_ptr().addr();
        for address in [base, last, other] {
            assert_eq!(state(address), COMMITTED);
        }
        for word in table.iter().step_by(512) {
            assert_eq!(word.swap(round, Relaxed), 0);
        }
        for word in cells.iter().step_by(512) {
            assert_eq!(word.replace(round), 0);
        }
        cells[N - 1].set(round);
        release(&cells[1..N - 1]);
        assert_eq!((cells[0].get(), cells[N - 1].get()), (round, round));
        assert!(cells[1..N - 1].iter().all(|word| word.get() == 0));
        assert_eq!(state(base + 4096), COMMITTED);
        cells[512].set(round);
        assert_eq!(cells[512].get(), round);
        drop(owner);
        assert_eq!((state(base), state(last)), (FREE, FREE));
        assert!(table.iter().step_by(512).all(|word| word.load(Relaxed) == round));
        drop(table);
        assert_eq!(state(other), FREE);
    }
}
