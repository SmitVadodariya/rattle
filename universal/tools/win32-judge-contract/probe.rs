// SPDX-License-Identifier: Apache-2.0
//! Test-only Win64 reservation contract. Never linked into antt or the judge.
#![deny(unsafe_op_in_unsafe_fn)]
#[cfg(not(all(target_os = "windows", target_env = "msvc", target_arch = "x86_64")))]
compile_error!("this probe requires a native x64 Windows runner");

use std::ffi::c_void;
use std::mem::{size_of, zeroed};
use std::ptr::{NonNull, null, null_mut};

type Handle = *mut c_void;
const MIB: usize = 1 << 20;
const CAP: usize = 64 * MIB;
const LOGICAL: usize = 1 << 10;
const WINDOW: usize = 1 << 16;
const COMMIT: u32 = 0x1000;
const RESERVE: u32 = 0x2000;
const DECOMMIT: u32 = 0x4000;
const RELEASE: u32 = 0x8000;
const FREE: u32 = 0x10000;
const PRIVATE: u32 = 0x20000;
const NOACCESS: u32 = 1;
const READWRITE: u32 = 4;
const EXTENDED_LIMITS: i32 = 9;
const PROCESS_MEMORY: u32 = 0x100;
const JOB_MEMORY: u32 = 0x200;

#[repr(C)]
struct SystemInfo {
    processor: u32,
    page: u32,
    min: usize,
    max: usize,
    mask: usize,
    count: u32,
    processor_type: u32,
    granularity: u32,
    level: u16,
    revision: u16,
}
#[repr(C)]
struct MemoryInfo {
    base: *mut c_void,
    allocation_base: *mut c_void,
    allocation_protect: u32,
    partition_id: u16,
    size: usize,
    state: u32,
    protect: u32,
    kind: u32,
}
#[repr(C)]
struct BasicLimits {
    per_process_cpu: i64,
    per_job_cpu: i64,
    flags: u32,
    min_working_set: usize,
    max_working_set: usize,
    max_processes: u32,
    affinity: usize,
    priority: u32,
    scheduling_class: u32,
}
#[repr(C)]
struct ExtendedLimits {
    basic: BasicLimits,
    io: [u64; 6],
    process: usize,
    job: usize,
    peak_process: usize,
    peak_job: usize,
}
#[repr(C)]
struct ProcessMemory {
    len: u32,
    faults: u32,
    peak_working_set: usize,
    working_set: usize,
    peak_paged_pool: usize,
    paged_pool: usize,
    peak_nonpaged_pool: usize,
    nonpaged_pool: usize,
    pagefile: usize,
    peak_pagefile: usize,
    private_usage: usize,
}
const _: () = {
    assert!(size_of::<SystemInfo>() == 48);
    assert!(size_of::<MemoryInfo>() == 48);
    assert!(size_of::<ExtendedLimits>() == 144);
    assert!(size_of::<ProcessMemory>() == 80);
};

#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetSystemInfo(info: *mut SystemInfo);
    fn GetCurrentProcess() -> Handle;
    fn GetLastError() -> u32;
    fn CloseHandle(handle: Handle) -> i32;
    fn CreateJobObjectW(attributes: *const c_void, name: *const u16) -> Handle;
    fn SetInformationJobObject(handle: Handle, class: i32, info: *const c_void, len: u32) -> i32;
    fn QueryInformationJobObject(
        handle: Handle, class: i32, info: *mut c_void, len: u32, out: *mut u32
    ) -> i32;
    fn AssignProcessToJobObject(job: Handle, process: Handle) -> i32;
    fn IsProcessInJob(process: Handle, job: Handle, result: *mut i32) -> i32;
    fn VirtualAlloc(at: *mut c_void, len: usize, mode: u32, protect: u32) -> *mut c_void;
    fn VirtualFree(at: *mut c_void, len: usize, free_type: u32) -> i32;
    fn VirtualQuery(at: *const c_void, info: *mut MemoryInfo, len: usize) -> usize;
    fn K32GetProcessMemoryInfo(process: Handle, info: *mut ProcessMemory, len: u32) -> i32;
}
fn os(result: i32, name: &str) {
    assert_ne!(result, 0, "{name}: Windows error {}", unsafe { GetLastError() });
}
struct Job(NonNull<c_void>);
impl Job {
    fn enter() -> Self {
        // SAFETY: No name, no inherited attributes, only this dedicated probe joins.
        let h = Self(NonNull::new(unsafe { CreateJobObjectW(null(), null()) }).expect("job"));
        let mut limits: ExtendedLimits = unsafe { zeroed() };
        limits.basic.flags = PROCESS_MEMORY | JOB_MEMORY;
        limits.process = CAP;
        limits.job = CAP;
        let job = h.0.as_ptr();
        unsafe {
            os(SetInformationJobObject(job, EXTENDED_LIMITS, (&limits as *const ExtendedLimits).cast(),
                size_of::<ExtendedLimits>() as u32), "set job cap");
            let process = GetCurrentProcess();
            os(AssignProcessToJobObject(job, process), "join strict test-only job");
            let mut member = 0;
            os(IsProcessInJob(process, job, &mut member), "read job membership");
            assert_eq!(member, 1);
        }
        let actual = h.limits();
        assert_eq!(actual.basic.flags & (PROCESS_MEMORY | JOB_MEMORY), PROCESS_MEMORY | JOB_MEMORY);
        assert_eq!((actual.process, actual.job), (CAP, CAP));
        h
    }
    fn limits(&self) -> ExtendedLimits {
        let mut out: ExtendedLimits = unsafe { zeroed() };
        unsafe {
            os(QueryInformationJobObject(self.0.as_ptr(), EXTENDED_LIMITS,
                (&mut out as *mut ExtendedLimits).cast(), size_of::<ExtendedLimits>() as u32,
                null_mut()), "read job limits");
        }
        out
    }
}
impl Drop for Job {
    fn drop(&mut self) {
        // This handle has only one owner; closing it does not remove membership.
        unsafe { CloseHandle(self.0.as_ptr()); }
    }
}
fn private_usage() -> usize {
    let mut out: ProcessMemory = unsafe { zeroed() };
    out.len = size_of::<ProcessMemory>() as u32;
    unsafe {
        os(K32GetProcessMemoryInfo(GetCurrentProcess(), &mut out, size_of::<ProcessMemory>() as u32),
            "process commit observation");
    }
    out.private_usage
}
fn metadata(at: *const c_void) -> MemoryInfo {
    let mut info: MemoryInfo = unsafe { zeroed() };
    assert_eq!(unsafe { VirtualQuery(at, &mut info, size_of::<MemoryInfo>()) }, size_of::<MemoryInfo>());
    info
}
struct Arena {
    base: NonNull<u8>,
    len: usize,
}
impl Arena {
    fn reserve(len: usize) -> Self {
        let p = unsafe { VirtualAlloc(null_mut(), len, RESERVE, NOACCESS) };
        Self { base: NonNull::new(p.cast()).expect("dedicated reservation"), len }
    }
    fn at(&self, byte: usize) -> *mut c_void {
        assert!(byte < self.len);
        self.base.as_ptr().wrapping_add(byte).cast()
    }
    fn state(&self, byte: usize, expected: u32) {
        let i = metadata(self.at(byte));
        assert_eq!(i.state, expected);
        assert_eq!(i.allocation_base, self.at(0));
        if expected == COMMIT {
            assert_eq!((i.protect, i.kind), (READWRITE, PRIVATE));
        }
    }
    fn commit(&mut self, byte: usize, len: usize) -> Result<(), u32> {
        assert!(len > 0 && byte.checked_add(len).is_some_and(|end| end <= self.len));
        let p = self.at(byte);
        let actual = unsafe { VirtualAlloc(p, len, COMMIT, READWRITE) };
        if actual.is_null() {
            let error = unsafe { GetLastError() };
            assert!(matches!(error, 8 | 1455 | 1816), "unexpected commit error {error}");
            return Err(error);
        }
        assert_eq!(actual, p);
        Ok(())
    }
    fn decommit(&mut self, first: usize, len: usize) {
        assert!(len > 0 && first.checked_add(len).is_some_and(|end| end <= self.len));
        unsafe { os(VirtualFree(self.at(first), len, DECOMMIT), "decommit owned interior"); }
    }
    // Callers ensure the requested cells are committed. No slices or references cross decommit.
    unsafe fn get(&self, word: usize) -> u64 {
        unsafe { self.at(word.checked_mul(8).unwrap()).cast::<u64>().read_volatile() }
    }
    unsafe fn set(&mut self, word: usize, value: u64) {
        unsafe { self.at(word.checked_mul(8).unwrap()).cast::<u64>().write_volatile(value); }
    }
}
impl Drop for Arena {
    fn drop(&mut self) {
        unsafe { os(VirtualFree(self.base.as_ptr().cast(), 0, RELEASE), "release entire reservation"); }
    }
}
// This is a modeled contract, not a judge implementation. Use checked, unmasked coordinates.
fn strict_window(place: usize, cells: usize) -> Option<std::ops::Range<usize>> {
    (place < cells).then(|| place..place.checked_add(WINDOW).unwrap())
}
fn pattern(index: usize, salt: u64) -> u64 { salt ^ ((index as u64) + 1) }
fn seed(a: &mut Arena, count: usize, salt: u64) {
    for k in 0..count { unsafe { a.set(k, pattern(k, salt)); } }
}
fn verify_after(a: &Arena, count: usize, salt: u64, first: usize, last: usize) {
    for k in 0..count {
        let expected = if (first..last).contains(&k) { 0 } else { pattern(k, salt) };
        assert_eq!(unsafe { a.get(k) }, expected, "word {k}");
    }
}
fn edges(a: &mut Arena, first: usize, last: usize, lo: usize, hi: usize) {
    // Only called after successful recommit. The interior should already be zero.
    for k in first..lo { unsafe { a.set(k, 0); } }
    for k in hi..last { unsafe { a.set(k, 0); } }
}
fn main() {
    let job = Job::enter();
    let mut sys: SystemInfo = unsafe { zeroed() };
    unsafe { GetSystemInfo(&mut sys); }
    let page = sys.page as usize;
    assert!(page.is_power_of_two() && page >= 512 && page.is_multiple_of(8));
    assert_eq!(sys.granularity as usize % page, 0);
    println!("native_bounds process_cap={CAP} job_cap={CAP} page={page} granularity={}", sys.granularity);

    let cells = LOGICAL + WINDOW;
    let bytes = (cells * 8).next_multiple_of(page);
    let mut a = Arena::reserve(bytes);
    let mut b = Arena::reserve(bytes);
    for x in [&mut a, &mut b] {
        x.state(bytes - page, RESERVE);
        x.commit(0, bytes).expect("separate window fits");
        x.state(bytes - page, COMMIT);
        assert!((0..cells).all(|k| unsafe { x.get(k) } == 0));
    }
    assert_ne!(a.at(0), b.at(0));
    let terminal = strict_window(LOGICAL - 1, LOGICAL).unwrap();
    assert_eq!(terminal.len(), WINDOW);
    let tail = terminal.end - 1;
    assert_eq!((a.at(terminal.start * 8).addr() - a.at(0).addr()) / 8, LOGICAL - 1);
    assert!(strict_window(LOGICAL, LOGICAL).is_none());
    assert!(strict_window(usize::MAX, LOGICAL).is_none());
    let salt_a = 1 << 32;
    let salt_b = 2 << 32;
    seed(&mut a, cells, salt_a);
    seed(&mut b, cells, salt_b);
    assert_eq!(unsafe { a.get(tail) }, pattern(tail, salt_a));
    assert_eq!(unsafe { b.get(tail) }, pattern(tail, salt_b));
    println!("window_controls separate=2 terminal_cells={WINDOW} inverse={} strict_rejects=2 zero_init_cells={}", LOGICAL - 1, 2 * cells);

    let mut charge = (0, 0, 0, 0);
    // Includes the unchanged Linux test's unaligned, tiny, empty and complete range shapes.
    for (first, last) in [(100usize, cells-7), (100, 105), (0, 0), (0, cells)] {
        seed(&mut a, cells, salt_a);
        let lo = (first * 8).next_multiple_of(page).min(last * 8);
        let hi = ((last * 8) / page * page).max(lo);
        if lo < hi {
            let before = private_usage();
            a.decommit(lo, hi-lo);
            let released = private_usage();
            for i in (lo..hi).step_by(page) { a.state(i, RESERVE); }
            a.commit(lo, hi-lo).expect("pages recommit at the same address");
            let restored = private_usage();
            for i in (lo..hi).step_by(page) { a.state(i, COMMIT); }
            charge = (hi-lo, before, released, restored);
        }
        edges(&mut a, first, last, lo/8, hi/8);
        verify_after(&a, cells, salt_a, first, last);
        verify_after(&b, cells, salt_b, 0, 0);
    }
    println!("range_controls cases=4 commit_observation interior={} private_before={} private_reserved={} private_recommitted={}",
        charge.0, charge.1, charge.2, charge.3);

    // Pressure uses only owned disposable memory in this child. Do not read a decommitted page.
    // A denied recommit leaves this experimental buffer explicitly unavailable.
    seed(&mut a, cells, salt_a);
    let first = page;
    let span = 4 * page;
    a.decommit(first, span);
    assert!(5 * page < bytes);
    let mut scratch = Arena::reserve(128 * MIB);
    let oversized = scratch.commit(0, 128 * MIB).expect_err("the real job cap must refuse 128 MiB");
    scratch.state(0, RESERVE);
    scratch.state(128 * MIB - page, RESERVE);
    let mut used = 0;
    while used + MIB <= CAP && scratch.commit(used, MIB).is_ok() { used += MIB; }
    while used + page <= CAP && scratch.commit(used, page).is_ok() { used += page; }
    assert!(used > 0 && used < CAP);
    let refusal = a.commit(first, span).expect_err("recommit must fail under the forced cap");
    for i in (first..first+span).step_by(page) { a.state(i, RESERVE); }
    for k in (0..first/8).chain((first+span)/8..cells) {
        assert_eq!(unsafe { a.get(k) }, pattern(k, salt_a));
    }
    verify_after(&b, cells, salt_b, 0, 0);
    let under_pressure = private_usage();
    let peak = job.limits();
    drop(scratch);
    a.commit(first, span).expect("bounded retry after pressure is released");
    verify_after(&a, cells, salt_a, first/8, (first+span)/8);
    verify_after(&b, cells, salt_b, 0, 0);

    let a_address = a.at(0);
    let b_address = b.at(0);
    drop(a);
    drop(b);
    assert_eq!(metadata(a_address).state, FREE);
    assert_eq!(metadata(b_address).state, FREE);
    println!("pressure_controls oversized_error={oversized} recommit_error={refusal} scratch_commit={used} private_under_pressure={under_pressure} reported_peak_process={} reported_peak_job={} neighbors_intact=true bounded_retry=true freed_reservations=2",
        peak.peak_process, peak.peak_job);
    println!("PASS scoped Win64 window/decommit/cap contract; judge not run");
}
