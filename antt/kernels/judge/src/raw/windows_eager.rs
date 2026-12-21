// SPDX-License-Identifier: Apache-2.0
//! Bounded eager backing for original Room/Words lifetimes in the actual
//! Win64 test path. This module never authorizes a Judge session.
#[cfg(not(all(target_arch="x86_64", target_env="msvc")))]
compile_error!("bounded Judge backing currently supports Windows x64 MSVC only");

use std::ffi::c_void;
use std::mem::{size_of,zeroed};
use std::ptr::null_mut;
use std::sync::{OnceLock,atomic::{AtomicUsize,Ordering}};

const RESERVE: u32 = 0x2000;
const COMMIT: u32 = 0x1000;
const RELEASE: u32 = 0x8000;
const READ_WRITE: u32 = 4;
const PRIVATE: u32 = 0x20000;

// Actual committed backing managed by this module, process-wide. This is
// intentionally not a replacement for a Job or an OS availability query.
// Ordinary mode has a bounded process ceiling, not an eager commitment of
// this amount. Test profiles remain separate and do not supply admission.
#[cfg(not(test))]
const BACKING_CEILING: usize = 256 << 20;
#[cfg(test)]
const BACKING_CEILING: usize = 64 << 20;
// The logical sizing policy and process-wide raw ceiling coincide in the
// normal bounded profile. Tests can separately model many minimum Sessions.
#[cfg(test)]
static FIXTURE_PROFILE: OnceLock<(usize,usize)> = OnceLock::new();

pub(super) fn address_space_policy()->usize {
    #[cfg(test)]
    if let Some(&(_,policy))=FIXTURE_PROFILE.get() {return policy}
    BACKING_CEILING
}

pub(super) fn available()->usize {
    backing_ceiling().saturating_sub(BACKED.load(Ordering::Acquire))
}

fn backing_ceiling()->usize {
    #[cfg(test)]
    if let Some(&(ceiling,_))=FIXTURE_PROFILE.get() {return ceiling}
    BACKING_CEILING
}

#[cfg(test)]
fn fixture_set_profile(ceil:usize,policy:usize) {
    let selected=FIXTURE_PROFILE.get_or_init(|| {
        assert_eq!(BACKED.load(Ordering::Acquire),0,"test profile requires a disposable process");
        (ceil,policy)
    });
    assert_eq!(*selected,(ceil,policy));
}

#[cfg(test)]
pub(crate) fn fixture_large_profile() {fixture_set_profile(256<<20,256<<20);}

#[cfg(test)]
pub(crate) fn fixture_semantic_profile() {
    // Larger semantic-tail fixture, isolated from minimum, Door and many-Session processes.
    // The actual allocation ledger still denies allocations above the raw ceiling.
    fixture_set_profile(3<<30,6<<30);
}

#[cfg(test)]
pub(crate) fn fixture_multi_session_profile() {
    // Known test maximum, selected only for a process dedicated to the original
    // 200-session fixture. Each actual Session/Hand retains the normal minimum.
    fixture_set_profile(5<<30,BACKING_CEILING);
}
static BACKED: AtomicUsize = AtomicUsize::new(0);
static PAGE: OnceLock<usize> = OnceLock::new();

#[repr(C)]
struct SystemInfo {
    arch:u16, reserved:u16, page:u32, min:usize, max:usize,
    mask:usize, count:u32, kind:u32, allocation_granularity:u32, level:u16, revision:u16,
}

#[repr(C)]
struct Region {
    base:usize, allocation:usize, allocation_protect:u32, partition:u16,
    bytes:usize, state:u32, protect:u32, kind:u32,
}
const _: () = { assert!(size_of::<SystemInfo>()==48); assert!(size_of::<Region>()==48); };

#[link(name="kernel32")]
unsafe extern "system" {
    fn GetNativeSystemInfo(out:*mut SystemInfo);
    fn VirtualAlloc(at:*mut c_void,bytes:usize,kind:u32,access:u32)->*mut c_void;
    fn VirtualFree(at:*mut c_void,bytes:usize,kind:u32)->i32;
    fn VirtualQuery(at:*const c_void,out:*mut Region,len:usize)->usize;
}

pub(super) fn page() -> usize {
    *PAGE.get_or_init(|| {
        // SAFETY: initialized integer-only record of the exact Win64 ABI.
        let mut info:SystemInfo=unsafe{zeroed()};
        unsafe{GetNativeSystemInfo(&mut info)};
        let page=info.page as usize;
        if !page.is_power_of_two() || page<4096 || info.arch!=9 {
            // Unrecognized geometry is not interpreted as a valid span.
            std::process::abort();
        }
        page
    })
}

fn rounded(bytes:usize)->Option<usize> {
    let mask=page()-1;
    (bytes!=0).then_some(bytes)?.checked_add(mask).map(|n| n & !mask)
}

fn verified(base:*mut u8,len:usize)->bool {
    let start=base.addr();
    let Some(end)=start.checked_add(len) else {return false};
    let mut cur=start;
    while cur<end {
        // SAFETY: VirtualQuery observes address state without touching the
        // addressed region; it only writes this properly sized record.
        let mut q:Region=unsafe{zeroed()};
        if unsafe{VirtualQuery(std::ptr::without_provenance::<c_void>(cur),&mut q,size_of::<Region>())}!=size_of::<Region>() {
            return false
        }
        let Some(next)=q.base.checked_add(q.bytes) else { return false };
        if q.allocation!=start || q.state!=COMMIT || q.protect!=READ_WRITE
            || q.kind!=PRIVATE || q.base>cur || next<=cur {return false}
        cur=next.min(end);
    }
    true
}

pub(super) fn map(bytes:usize)->Option<*mut u8> {
    let charge=rounded(bytes)?;
    BACKED.fetch_update(Ordering::AcqRel,Ordering::Acquire, |before|
        before.checked_add(charge).filter(|&n| n<=backing_ceiling())).ok()?;
    // SAFETY: a fresh, completely committed, non-executable private
    // allocation; no existing reservation is replaced.
    let p=unsafe{VirtualAlloc(null_mut(),charge,RESERVE|COMMIT,READ_WRITE)}.cast::<u8>();
    if p.is_null() {
        #[cfg(all(test,feature="win-budget-preflight"))]
        {
            let error=std::io::Error::last_os_error().raw_os_error();
            FIXTURE_ALLOC_ERROR.set(error);
        }
        BACKED.fetch_sub(charge,Ordering::AcqRel);
        return None
    }
    if !verified(p,charge) {
        // SAFETY: no reference was constructed; this is the exact new base.
        unsafe{unmap(p,bytes)};
        return None
    }
    Some(p)
}

/// Exact original base and byte geometry of an allocation returned by map.
/// No local or shared reader may outlive this owner operation.
pub(super) unsafe fn unmap(base:*mut u8,bytes:usize) {
    let charge=rounded(bytes).expect("original backing extent");
    // SAFETY: caller vouches for the final owner and original Win32 base.
    if unsafe{VirtualFree(base.cast(),0,RELEASE)}==0 {
        // Never advertise credit for backing not confirmed released.
        std::process::abort();
    }
    let before=BACKED.fetch_sub(charge,Ordering::AcqRel);
    assert!(before>=charge);
}

#[cfg(test)]
pub(crate) fn fixture_backed_bytes()->usize {BACKED.load(Ordering::Acquire)}

#[cfg(test)]
pub(crate) struct FixtureBallast(*mut u8,usize);

#[cfg(test)]
pub(crate) fn fixture_ballast(bytes:usize)->Option<FixtureBallast> {
    map(bytes).map(|base|FixtureBallast(base,bytes))
}

#[cfg(test)]
impl Drop for FixtureBallast {
    fn drop(&mut self) {
        // SAFETY: no references are exposed by this test-only owned ballast.
        unsafe{unmap(self.0,self.1)}
    }
}

#[cfg(all(test,feature="win-budget-preflight"))]
std::thread_local! {
    static FIXTURE_ALLOC_ERROR: std::cell::Cell<Option<i32>> = const {std::cell::Cell::new(None)};
}

#[cfg(all(test,feature="win-budget-preflight"))]
pub(crate) fn fixture_alloc_error() -> Option<i32> {FIXTURE_ALLOC_ERROR.take()}
