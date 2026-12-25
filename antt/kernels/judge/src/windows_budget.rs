// SPDX-License-Identifier: Apache-2.0
//! Read-only Win64 observations and conservative ordinary startup planning.
//! An observation is never allocation authority. The real backing owner checks each allocation.
//!
//! `GetNativeSystemInfo` supplies geometry, not an allocation guarantee. A NULL
//! Job query only reports the immediate job; ancestor charge restrictions are
//! explicitly unknown. `None` never means "unlimited".

const ARCH_X64: u16 = 9;

#[derive(Debug, Clone, Copy)]
pub(crate) struct SystemGeometry {
    pub(crate) architecture: u16,
    pub(crate) page_size: u32,
    pub(crate) allocation_granularity: u32,
    pub(crate) min_user_address: usize,
    pub(crate) max_user_address: usize,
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
}

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub(crate) enum DiscoverError {
    NativeCall(&'static str, u32),
    Geometry,
    InvalidJobLimits,
}

pub(crate) fn native_page_size() -> Option<usize> {
    let sys = crate::raw::windows_system_geometry();
    let page = sys.page_size as usize;
    (sys.architecture == ARCH_X64 && page.is_power_of_two() && page >= 4096).then_some(page)
}

fn observe() -> Result<Observation, DiscoverError> {
    let sys = crate::raw::windows_system_geometry();
    let user_va_span = sys
        .max_user_address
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
    let sample = crate::raw::windows_memory_observation()?;
    Ok(Observation {
        user_va_span,
        page_size: sys.page_size,
        allocation_granularity: sys.allocation_granularity,
        private_commit: sample.private_commit,
        reported_commit_limit: sample.reported_commit_limit,
        available_commit_hint: sample.available_commit_hint,
        immediate_job_at_observation: sample.immediate_job_at_observation,
    })
}

/// Workload geometry only. Actual backing allocation and ownership are
/// checked by the allocator before the ordinary `Session` is published.
pub(crate) struct StartupPlan {
    pub(crate) terms: usize,
    pub(crate) largest_heap: usize,
}

pub(crate) fn ordinary_startup(managed_available: usize) -> Option<StartupPlan> {
    plan(&observe().ok()?, managed_available)
}

fn plan(obs: &Observation, managed_available: usize) -> Option<StartupPlan> {
    // Do not plan to spend the process's or the machine's last available commit.
    // Local candidates still contend; the independent actual page ledger and
    // VirtualAlloc enforce authority, even after a race or stricter ancestor.
    const MIB: usize = 1 << 20;
    const OS_MARGIN: usize = 16 * MIB;
    const MIN_INITIAL: usize = 22 * MIB;
    let mut observed = usize::try_from(obs.available_commit_hint).ok()?;
    if let Some(job) = obs.immediate_job_at_observation {
        for limit in [job.configured_process_commit, job.configured_job_commit]
            .into_iter()
            .flatten()
        {
            // For a job-wide limit this is only an upper bound: siblings'
            // charge is unknown and the OS, not this subtraction, governs it.
            observed = observed.min(limit.saturating_sub(obs.private_commit));
        }
    }
    let usable = observed.saturating_sub(OS_MARGIN).min(managed_available);
    if usable < MIN_INITIAL {
        return None;
    }
    // Sizes up to 1 << 25 words (~451 MiB eager Memory) leave room inside the 768 MiB
    // process backing ceiling even while Hand::task overlaps old (1 << 23, ~115 MiB)
    // and new Memory alongside Terms WordPages and Globals.
    let largest_heap = if usable >= 640 * MIB {
        1 << 25
    } else if usable >= 320 * MIB {
        1 << 24
    } else if usable >= 160 * MIB {
        1 << 23
    } else if usable >= 96 * MIB {
        1 << 22
    } else if usable >= 64 * MIB {
        1 << 21
    } else if usable >= 40 * MIB {
        1 << 20
    } else {
        1 << 19
    };
    let terms = if usable >= 96 * MIB {
        1 << 24
    } else if usable >= 48 * MIB {
        1 << 22
    } else {
        1 << 20
    };
    Some(StartupPlan {
        terms,
        largest_heap,
    })
}
