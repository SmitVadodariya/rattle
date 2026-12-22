// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! Narrow wrappers for Windows memory telemetry. These calls grant no memory and do
//! not replace a Job Object, an allocator ceiling, or the Judge's owned backing ledger.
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
#[derive(Debug, Clone, Copy, Default)]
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

/// Snapshot of this process's resident working set and private commit.
#[derive(Debug, Clone, Copy)]
pub struct Process {
    pub working_set: u64,
    private_commit: u64,
}

impl Process {
    pub fn charge(&self) -> u64 {
        self.working_set.max(self.private_commit)
    }
}

/// Reads working set and private commit via `K32GetProcessMemoryInfo`.
pub fn process() -> Option<Process> {
    let cb = u32::try_from(size_of::<ProcessMemoryCountersEx>()).ok()?;
    let mut native = ProcessMemoryCountersEx {
        cb,
        ..Default::default()
    };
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

/// Snapshot of system memory status reported by `GlobalMemoryStatusEx`.
#[derive(Debug, Clone, Copy)]
pub struct System {
    native: MemoryStatusEx,
}

impl System {
    pub fn policy(&self) -> u64 {
        self.native.total_phys.min(self.native.total_page_file) / 10 * 9
    }

    pub fn free(&self) -> u64 {
        self.native
            .avail_phys
            .min(self.native.avail_page_file)
            .min(self.native.avail_virtual)
    }

    pub fn left(&self, limit: u64, charge: u64) -> u64 {
        self.free()
            .saturating_sub(self.policy() / 9)
            .min(limit.min(self.policy()).saturating_sub(charge))
    }
}

/// Reads system memory counters via `GlobalMemoryStatusEx`.
pub fn system() -> Option<System> {
    let length = u32::try_from(size_of::<MemoryStatusEx>()).ok()?;
    let mut native = MemoryStatusEx {
        length,
        ..Default::default()
    };
    // SAFETY: initialized repr(C) storage is writable for the full value; no aliases are lent.
    let result = unsafe { GlobalMemoryStatusEx(&mut native) };
    if result == 0
        || native.total_phys == 0
        || native.total_page_file == 0
        || native.total_virtual == 0
        || native.avail_phys > native.total_phys
        || native.avail_page_file > native.total_page_file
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

    #[test]
    fn observes_real_private_commit_and_resident_working_set() {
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
        drop(held);
    }
}
