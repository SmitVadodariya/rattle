// SPDX-License-Identifier: Apache-2.0
//! Read-only Win64 observations and conservative ordinary startup planning.
//! An observation is never allocation authority. The real backing owner checks each allocation.
//!
//! GetNativeSystemInfo supplies geometry, not an allocation guarantee. A NULL
//! Job query only reports the immediate job; ancestor charge restrictions are
//! explicitly unknown. None never means "unlimited".

use std::ffi::c_void;
use std::mem::{size_of, zeroed};
use std::ptr::null_mut;

type Handle = *mut c_void;
const EXTENDED_LIMITS: i32 = 9;
const PROCESS_MEMORY_LIMIT: u32 = 0x0000_0100;
const JOB_MEMORY_LIMIT: u32 = 0x0000_0200;
const ARCH_X64: u16 = 9;

#[repr(C)]
struct SystemInfo {
    architecture: u16,
    reserved: u16,
    page_size: u32,
    min_user_address: usize,
    max_user_address: usize,
    active_processor_mask: usize,
    processors: u32,
    processor_type: u32,
    allocation_granularity: u32,
    processor_level: u16,
    processor_revision: u16,
}

#[repr(C)]
#[derive(Default)]
struct MemoryStatus {
    len: u32,
    load: u32,
    total_physical: u64,
    available_physical: u64,
    reported_commit_limit: u64,
    available_commit_hint: u64,
    total_virtual: u64,
    available_virtual: u64,
    extended_virtual: u64,
}

#[repr(C)]
#[derive(Default)]
struct ProcessMemory {
    len: u32,
    page_faults: u32,
    peak_working_set: usize,
    working_set: usize,
    peak_paged_pool: usize,
    paged_pool: usize,
    peak_nonpaged_pool: usize,
    nonpaged_pool: usize,
    pagefile: usize,
    peak_pagefile: usize,
    private_commit: usize,
}

#[repr(C)]
#[derive(Default)]
struct BasicLimits {
    process_time_limit: i64,
    job_time_limit: i64,
    flags: u32,
    min_working_set: usize,
    max_working_set: usize,
    max_processes: u32,
    affinity: usize,
    priority_class: u32,
    scheduling_class: u32,
}

#[repr(C)]
#[derive(Default)]
struct ExtendedLimits {
    basic: BasicLimits,
    io_counters: [u64; 6],
    process_memory: usize,
    job_memory: usize,
    peak_process_memory: usize,
    peak_job_memory: usize,
}

const _: () = {
    assert!(size_of::<SystemInfo>() == 48);
    assert!(size_of::<MemoryStatus>() == 64);
    assert!(size_of::<ProcessMemory>() == 80);
    assert!(size_of::<ExtendedLimits>() == 144);
};

#[link(name="kernel32")]
unsafe extern "system" {
    fn GetCurrentProcess() -> Handle;
    fn GetLastError() -> u32;
    fn GetNativeSystemInfo(info: *mut SystemInfo);
    fn GlobalMemoryStatusEx(info: *mut MemoryStatus) -> i32;
    fn K32GetProcessMemoryInfo(process: Handle, out: *mut ProcessMemory, len: u32) -> i32;
    fn IsProcessInJob(process: Handle, job: Handle, out: *mut i32) -> i32;
    fn QueryInformationJobObject(
        job: Handle,
        kind: i32,
        out: *mut c_void,
        len: u32,
        actual: *mut u32,
    ) -> i32;
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(crate) struct ImmediateJob {
    // Absence means no explicit limit was reported at this level, not that
    // ancestors (or a different charge control) permit unlimited commitment.
    pub(crate) configured_process_commit: Option<usize>,
    pub(crate) configured_job_commit: Option<usize>,
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(crate) struct Observation {
    pub(crate) user_va_span: usize,
    pub(crate) page_size: u32,
    pub(crate) allocation_granularity: u32,
    pub(crate) private_commit: usize,
    pub(crate) reported_commit_limit: u64,
    pub(crate) available_commit_hint: u64,
    pub(crate) immediate_job_at_observation: Option<ImmediateJob>,
    // Deliberately no "effective job limit", "available judge memory", or
    // method to convert this observation to the Unix address_space() result.
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(crate) enum DiscoverError {
    NativeCall(&'static str, u32),
    Geometry,
    InvalidJobLimits,
}

fn native_ok(code: i32, api: &'static str) -> Result<(), DiscoverError> {
    if code != 0 {
        return Ok(());
    }
    // SAFETY: reads the calling thread's error code immediately after the failed call.
    Err(DiscoverError::NativeCall(api, unsafe { GetLastError() }))
}

fn system_info() -> SystemInfo {
    // SAFETY: integer-only correctly laid out writable Win64 SYSTEM_INFO.
    let mut info:SystemInfo=unsafe{zeroed()};
    unsafe{GetNativeSystemInfo(&mut info)};
    info
}

pub(crate) fn native_page_size()->Option<usize> {
    let sys=system_info();
    let page=sys.page_size as usize;
    (sys.architecture==ARCH_X64 && page.is_power_of_two() && page>=4096).then_some(page)
}

fn observe() -> Result<Observation, DiscoverError> {
    let sys=system_info();
    let user_va_span = sys.max_user_address
        .checked_sub(sys.min_user_address)
        .and_then(|d| d.checked_add(1))
        .filter(|&d| d >= sys.allocation_granularity as usize)
        .ok_or(DiscoverError::Geometry)?;
    if sys.architecture != ARCH_X64
        || !sys.page_size.is_power_of_two()
        || !sys.allocation_granularity.is_power_of_two()
        || sys.allocation_granularity < sys.page_size
    {
        return Err(DiscoverError::Geometry);
    }
    let mut status = MemoryStatus {
        len: size_of::<MemoryStatus>() as u32,
        ..Default::default()
    };
    // SAFETY: status is writable and carries the required native length.
    native_ok(unsafe { GlobalMemoryStatusEx(&mut status) }, "GlobalMemoryStatusEx")?;
    // SAFETY: this does not own or close an OS handle; it retrieves a process pseudohandle.
    let proc = unsafe { GetCurrentProcess() };
    let mut memory = ProcessMemory {
        len: size_of::<ProcessMemory>() as u32,
        ..Default::default()
    };
    // SAFETY: the pseudohandle is valid and memory is a writable native record.
    native_ok(
        unsafe { K32GetProcessMemoryInfo(proc, &mut memory, size_of::<ProcessMemory>() as u32) },
        "K32GetProcessMemoryInfo",
    )?;
    if memory.private_commit == 0 {
        return Err(DiscoverError::Geometry);
    }
    let mut member = 0;
    // SAFETY: NULL requests membership in any job. The BOOL output is writable.
    native_ok(unsafe { IsProcessInJob(proc, null_mut(), &mut member) }, "IsProcessInJob")?;
    let immediate_job_at_observation = if member != 0 {
        let mut limits = ExtendedLimits::default();
        let len = size_of::<ExtendedLimits>() as u32;
        let mut written = 0;
        // SAFETY: NULL queries only the immediate job; valid writable record/length.
        native_ok(unsafe {
            QueryInformationJobObject(
                null_mut(), EXTENDED_LIMITS, (&raw mut limits).cast(), len, &mut written,
            )
        }, "QueryInformationJobObject")?;
        if written != len {
            return Err(DiscoverError::InvalidJobLimits);
        }
        let get = |flag, amount| {
            if limits.basic.flags & flag == 0 {
                Ok(None)
            } else if amount != 0 {
                Ok(Some(amount))
            } else {
                Err(DiscoverError::InvalidJobLimits)
            }
        };
        Some(ImmediateJob {
            configured_process_commit: get(PROCESS_MEMORY_LIMIT, limits.process_memory)?,
            configured_job_commit: get(JOB_MEMORY_LIMIT, limits.job_memory)?,
        })
    } else {
        None
    };
    Ok(Observation {
        user_va_span,
        page_size: sys.page_size,
        allocation_granularity: sys.allocation_granularity,
        private_commit: memory.private_commit,
        reported_commit_limit: status.reported_commit_limit,
        available_commit_hint: status.available_commit_hint,
        immediate_job_at_observation,
    })
}

/// Workload geometry only. Actual backing allocation and ownership are
/// checked by the allocator before the ordinary Session is published.
pub(crate) struct StartupPlan {
    pub(crate) terms: usize,
    pub(crate) largest_heap: usize,
}

pub(crate) fn ordinary_startup(managed_available:usize) -> Option<StartupPlan> {
    plan(&observe().ok()?,managed_available)
}

fn plan(obs:&Observation,managed_available:usize)->Option<StartupPlan> {
    // Do not plan to spend the process's or the machine's last available commit.
    // Local candidates still contend; the independent actual page ledger and
    // VirtualAlloc enforce authority, even after a race or stricter ancestor.
    const MIB:usize=1<<20;
    const OS_MARGIN:usize=16*MIB;
    const MIN_INITIAL:usize=22*MIB;
    let mut observed=usize::try_from(obs.available_commit_hint).ok()?;
    if let Some(job)=obs.immediate_job_at_observation {
        for limit in [job.configured_process_commit,job.configured_job_commit].into_iter().flatten() {
            // For a job-wide limit this is only an upper bound: siblings'
            // charge is unknown and the OS, not this subtraction, governs it.
            observed=observed.min(limit.saturating_sub(obs.private_commit));
        }
    }
    let usable=observed.saturating_sub(OS_MARGIN).min(managed_available);
    if usable<MIN_INITIAL {return None}
    let largest_heap=if usable>=64*MIB {1<<21}
        else if usable>=40*MIB {1<<20} else {1<<19};
    // Logical term address space is reserved, not committed all at once.
    // Initial Words commitment is always small; the Windows owner accounts
    // and verifies every later committed span before making it readable.
    let terms=if usable>=96*MIB {1<<24}
        else if usable>=48*MIB {1<<22} else {1<<20};
    Some(StartupPlan{terms,largest_heap})
}

#[cfg(test)]
pub(crate) mod fixture_job {
    use super::*;

    // Test only: an anonymous Job without kill-on-close. No other process or
    // Job is changed; the test harness puts only its disposable process in it.
    #[link(name="kernel32")]
    unsafe extern "system" {
        fn CreateJobObjectW(attrs:*mut c_void,name:*const u16)->Handle;
        fn SetInformationJobObject(job:Handle,kind:i32,info:*const c_void,len:u32)->i32;
        fn AssignProcessToJobObject(job:Handle,process:Handle)->i32;
        fn CloseHandle(handle:Handle)->i32;
    }
    pub(crate) struct Job(Handle);
    impl Job {
        pub(crate) fn new() -> Result<Self,DiscoverError> {
            // SAFETY: null attributes and name create an anonymous private handle.
            let raw=unsafe{CreateJobObjectW(null_mut(),std::ptr::null())};
            native_ok(i32::from(!raw.is_null()),"CreateJobObjectW")?;
            Ok(Self(raw))
        }
        pub(crate) fn attach_current_process(&self) -> Result<(),DiscoverError> {
            // SAFETY: keeps the Job handle alive and uses only this process pseudohandle.
            native_ok(unsafe{AssignProcessToJobObject(self.0,GetCurrentProcess())},"AssignProcessToJobObject")
        }
        pub(crate) fn cap(&self, bytes:usize) -> Result<(),DiscoverError> {
            assert!(bytes>0);
            let mut info=ExtendedLimits::default();
            info.basic.flags=PROCESS_MEMORY_LIMIT;
            info.process_memory=bytes;
            let len=size_of::<ExtendedLimits>() as u32;
            // SAFETY: well-sized native structure supplied for this live Job.
            native_ok(unsafe{SetInformationJobObject(self.0,EXTENDED_LIMITS,(&raw const info).cast(),len)},
                "SetInformationJobObject")?;
            let mut got=ExtendedLimits::default();
            let mut written=0;
            // SAFETY: only queries this explicit Job into an initialized record.
            native_ok(unsafe{QueryInformationJobObject(self.0,EXTENDED_LIMITS,(&raw mut got).cast(),len,&mut written)},
                "QueryInformationJobObject")?;
            if written!=len || got.basic.flags & PROCESS_MEMORY_LIMIT==0 || got.process_memory!=bytes {
                return Err(DiscoverError::InvalidJobLimits)
            }
            Ok(())
        }
    }
    impl Drop for Job {
        fn drop(&mut self) {
            // SAFETY: this is the original uniquely-owned Job handle, closed once.
            assert_ne!(unsafe{CloseHandle(self.0)},0);
        }
    }
    pub(crate) fn private_commit()->usize {observe().expect("real Win32 process commit observation").private_commit}
}
