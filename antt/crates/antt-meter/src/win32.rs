// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! Narrow wrappers for Windows memory telemetry. These calls grant no memory and do
//! not replace a Job Object, an allocator ceiling, or the Judge's owned backing ledger.
#![allow(unsafe_code)]
#![deny(unsafe_op_in_unsafe_fn, clippy::undocumented_unsafe_blocks)]

use std::ffi::c_void;
use std::mem::size_of;

#[repr(C)]
#[derive(Default)]
struct ProcessMemoryCountersEx {
    cb: u32,
    page_fault_count: u32,
    peak_working_set_size: usize,
    working_set_size: usize,
    quota_peak_paged_pool_usage: usize,
    quota_paged_pool_usage: usize,
    quota_peak_non_paged_pool_usage: usize,
    quota_non_paged_pool_usage: usize,
    pagefile_usage: usize,
    peak_pagefile_usage: usize,
    private_usage: usize,
}

#[repr(C)]
#[derive(Default)]
struct MemoryStatusEx {
    length: u32,
    memory_load: u32,
    total_phys: u64,
    avail_phys: u64,
    total_page_file: u64,
    avail_page_file: u64,
    total_virtual: u64,
    avail_virtual: u64,
    avail_extended_virtual: u64,
}

const _: () = assert!(size_of::<ProcessMemoryCountersEx>() == 8 + 9 * size_of::<usize>());
const _: () = assert!(size_of::<MemoryStatusEx>() == 64);

#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetCurrentProcess() -> *mut c_void;
    fn K32GetProcessMemoryInfo(
        process: *mut c_void,
        counters: *mut ProcessMemoryCountersEx,
        size: u32,
    ) -> i32;
    fn GlobalMemoryStatusEx(buffer: *mut MemoryStatusEx) -> i32;
}

pub(super) struct Process {
    pub(super) working_set: u64,
    private_commit: u64,
}

impl Process {
    pub(super) fn charge(&self) -> u64 {
        self.working_set.max(self.private_commit)
    }
}

pub(super) fn process() -> Option<Process> {
    let cb = u32::try_from(size_of::<ProcessMemoryCountersEx>()).ok()?;
    let mut native = ProcessMemoryCountersEx { cb, ..Default::default() };
    // SAFETY: the pseudo-handle refers to this process and does not need closing.
    // The initialized repr(C) output is valid/writable for exactly cb bytes, with no aliases.
    let result = unsafe { K32GetProcessMemoryInfo(GetCurrentProcess(), &mut native, cb) };
    if result == 0 || native.working_set_size == 0 || native.private_usage == 0 {
        return None;
    }
    Some(Process {
        working_set: u64::try_from(native.working_set_size).ok()?,
        private_commit: u64::try_from(native.private_usage).ok()?,
    })
}

pub(super) struct System {
    native: MemoryStatusEx,
}

impl System {
    pub(super) fn policy(&self) -> u64 {
        self.native.total_phys.min(self.native.total_page_file) / 10 * 9
    }

    pub(super) fn free(&self) -> u64 {
        self.native.avail_phys.min(self.native.avail_page_file).min(self.native.avail_virtual)
    }

    pub(super) fn left(&self, limit: u64, charge: u64) -> u64 {
        self.free()
            .saturating_sub(self.policy() / 9)
            .min(limit.min(self.policy()).saturating_sub(charge))
    }
}

pub(super) fn system() -> Option<System> {
    let length = u32::try_from(size_of::<MemoryStatusEx>()).ok()?;
    let mut native = MemoryStatusEx { length, ..Default::default() };
    // SAFETY: initialized repr(C) storage is writable for the full value; no aliases are lent.
    let result = unsafe { GlobalMemoryStatusEx(&mut native) };
    if result == 0 || native.total_phys == 0 || native.total_page_file == 0
        || native.total_virtual == 0 || native.avail_phys > native.total_phys
        || native.avail_virtual > native.total_virtual
    {
        return None;
    }
    Some(System { native })
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::hint::black_box;
    use std::sync::{Arc, Mutex, atomic::{AtomicU64, Ordering}};
    use std::thread::{Builder, sleep};
    use std::time::{Duration, Instant};

    static ALONE: Mutex<()> = Mutex::new(());

    #[test]
    fn observes_real_private_commit_and_resident_working_set() {
        let _alone = ALONE.lock().unwrap();
        let before = process().expect("native process sample");
        let mut held = vec![0u8; 64 << 20];
        for p in held.chunks_mut(4096) {
            p[0] = 1;
        }
        black_box(&held);
        let after = process().expect("native process sample after allocation");
        assert!(after.private_commit >= before.private_commit + (48 << 20));
        assert!(after.working_set > 0);
        let s = system().expect("native system sample");
        assert!(s.policy() > 0);
        assert!(s.free() <= s.native.avail_phys);
        assert!(s.free() <= s.native.avail_page_file);
        assert!(s.free() <= s.native.avail_virtual);
        assert_eq!(s.left(0, after.charge()), 0);
        assert!(s.left(after.charge().saturating_add(1024), after.charge()) <= 1024);
        println!(
            "native os: requested=67108864 touched={} page_first_byte=0x01              before_working_set={} before_private_commit={} after_working_set={}              after_private_commit={} policy={} free={} left_at_0={} left_at_charge_plus_1024={}",
            held.chunks(4096).filter(|p| p[0] == 1).count(),
            before.working_set, before.private_commit, after.working_set,
            after.private_commit, s.policy(), s.free(), s.left(0, after.charge()),
            s.left(after.charge().saturating_add(1024), after.charge())
        );
        drop(held);
    }

    #[test]
    fn the_real_watcher_observes_charge_growth() {
        let _alone = ALONE.lock().unwrap();
        let initial = process().expect("native process sample").charge();
        let limit = initial + (32 << 20);
        let over = Arc::new(AtomicU64::new(0));
        let observer = over.clone();
        let used = super::super::run(Builder::new(), limit, |held| over.store(held, Ordering::Release),
            move |_| {
                let mut bytes = vec![0u8; 64 << 20];
                for p in bytes.chunks_mut(4096) {
                    p[0] = 1;
                }
                black_box(&bytes);
                let deadline = Instant::now() + Duration::from_secs(5);
                while observer.load(Ordering::Acquire) == 0 && Instant::now() < deadline {
                    sleep(Duration::from_millis(10));
                }
                black_box(&bytes);
                bytes.len()
            }).expect("accepted telemetry preflight").expect("worker did not panic");
        let observed = over.load(Ordering::Acquire);
        assert_eq!(used, 64 << 20);
        assert!(observed > limit && observed < u64::MAX);
        println!("native watcher: input_bytes={used} initial_charge={initial} limit={limit} callback_charge={observed}");
    }
}
