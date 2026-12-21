// SPDX-License-Identifier: Apache-2.0
//! Checked eager backing for original Room lifetimes and stable native Words
//! reservations. The backing owner alone does not authorize a Judge session.
#[cfg(not(all(target_arch="x86_64", target_env="msvc")))]
compile_error!("bounded Judge backing currently supports Windows x64 MSVC only");

use std::ffi::c_void;
use std::mem::{size_of,zeroed};
use std::ptr::null_mut;
use std::sync::{OnceLock,atomic::{AtomicBool,AtomicUsize,Ordering}};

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
static PAGE: OnceLock<Option<usize>> = OnceLock::new();

#[repr(C)]
struct Region {
    base:usize, allocation:usize, allocation_protect:u32, partition:u16,
    bytes:usize, state:u32, protect:u32, kind:u32,
}
const _: () = { assert!(size_of::<Region>()==48); };

#[link(name="kernel32")]
unsafe extern "system" {
    fn VirtualAlloc(at:*mut c_void,bytes:usize,kind:u32,access:u32)->*mut c_void;
    fn VirtualFree(at:*mut c_void,bytes:usize,kind:u32)->i32;
    fn VirtualQuery(at:*const c_void,out:*mut Region,len:usize)->usize;
}

fn native_page()->Option<usize> {*PAGE.get_or_init(crate::windows_budget::native_page_size)}

pub(super) fn page() -> usize {
    native_page().expect("existing backing has validated Win64 page geometry")
}

fn rounded(bytes:usize)->Option<usize> {
    let mask=native_page()?-1;
    (bytes!=0).then_some(bytes)?.checked_add(mask).map(|n| n & !mask)
}

fn verified(base:*mut u8,start:usize,len:usize)->bool {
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
        if q.allocation!=base.addr() || q.state!=COMMIT || q.protect!=READ_WRITE
            || q.kind!=PRIVATE || q.base>cur || next<=cur {return false}
        cur=next.min(end);
    }
    true
}

fn charge(bytes:usize)->Option<()> {
    BACKED.fetch_update(Ordering::AcqRel,Ordering::Acquire, |before|
        before.checked_add(bytes).filter(|&n| n<=backing_ceiling())).ok()?;
    Some(())
}

fn allocation_error() {
    #[cfg(all(test,feature="win-budget-preflight"))]
    {
        let error=std::io::Error::last_os_error().raw_os_error();
        FIXTURE_ALLOC_ERROR.set(error);
    }
}

pub(super) fn map(bytes:usize)->Option<*mut u8> {
    let charge_bytes=rounded(bytes)?;
    charge(charge_bytes)?;
    // SAFETY: a fresh, completely committed, non-executable private
    // allocation; no existing reservation is replaced.
    let p=unsafe{VirtualAlloc(null_mut(),charge_bytes,RESERVE|COMMIT,READ_WRITE)}.cast::<u8>();
    if p.is_null() {
        allocation_error();
        BACKED.fetch_sub(charge_bytes,Ordering::AcqRel);
        return None
    }
    if !verified(p,p.addr(),charge_bytes) {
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

/// Owns a single stable virtual reservation for the ordinary shared Words
/// arena. The uncommitted tail contains no live Rust references. Growth only
/// commits never-published pages and never moves, releases or protects old views.
pub(super) struct WordPages {
    root:*mut u8,
    reserved:usize,
    committed:AtomicUsize,
    failed_verification:AtomicBool,
}

impl WordPages {
    pub(super) fn new(initial:usize,maximum:usize)->Option<Self> {
        let reserved=rounded(maximum)?;
        // SAFETY: no access to this uncommitted reservation is published.
        let root=unsafe{VirtualAlloc(null_mut(),reserved,RESERVE,READ_WRITE)}.cast::<u8>();
        if root.is_null(){allocation_error();return None}
        let owner=Self{root,reserved,committed:AtomicUsize::new(0),failed_verification:AtomicBool::new(false)};
        owner.grow(0,initial).then_some(owner)
    }

    pub(super) fn base(&self)->*mut u8 {self.root}

    /// Caller serializes activity with Words' growth lock, and publishes the
    /// updated mask only afterwards. Failed verification is irreversible for
    /// this owner but cannot revoke prior views. Its backing stays charged.
    pub(super) fn grow(&self,from:usize,to:usize)->bool {
        let Some(start)=(if from==0 {Some(0)} else {rounded(from)}) else {return false};
        let Some(end)=rounded(to) else {return false};
        if from!=start || to!=end || end<=start || end>self.reserved
            || self.failed_verification.load(Ordering::Acquire)
            || self.committed.load(Ordering::Acquire)!=start {
            return false
        }
        let amount=end-start;
        if charge(amount).is_none(){return false}
        let at=self.root.wrapping_add(start);
        // SAFETY: exact uncommitted page-aligned tail of the live reservation.
        let got=unsafe{VirtualAlloc(at.cast(),amount,COMMIT,READ_WRITE)}.cast::<u8>();
        if got.is_null() {
            allocation_error();
            BACKED.fetch_sub(amount,Ordering::AcqRel);
            return false
        }
        // Exact page alignment and no replacement are Win32 contract bounds.
        // A surprising returned address cannot be published or silently credited.
        if got!=at {std::process::abort()}
        self.committed.store(end,Ordering::Release);
        if !verified(self.root,at.addr(),amount) {
            self.failed_verification.store(true,Ordering::Release);
            return false
        }
        true
    }
}

impl Drop for WordPages {
    fn drop(&mut self) {
        // SAFETY: the only release action uses the original reservation base,
        // after the owning Words object and any references are no longer used.
        if unsafe{VirtualFree(self.root.cast(),0,RELEASE)}==0 {std::process::abort()}
        let used=*self.committed.get_mut();
        let before=BACKED.fetch_sub(used,Ordering::AcqRel);
        assert!(before>=used);
    }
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
