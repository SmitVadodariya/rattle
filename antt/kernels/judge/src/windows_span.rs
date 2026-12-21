// SPDX-License-Identifier: Apache-2.0
//! Experimental monotonic local Judge arena for Win64.
//! This is not wired to Machine: existing Room assumes every potential window
//! is already accessible. This owner grants only individually validated borrows.

use crate::heap_placement::{
    finish_fresh_metadata, limbs_mixed, matching_parts, matching_row_hint, mix, used_limb_count,
    wide_limb_start,
};
use crate::heap_tables::{Tier, find_in_table, grown_table_bits, rehash_vacancy, route_tables};
use crate::limit::Limit;
use crate::room_bounds::{cell_range, extent_end};
use crate::value::{Header, Kind, PLACE, Tag, Val};
use std::cell::{Cell, OnceCell};
use std::collections::BTreeMap;
use std::ffi::c_void;
use std::mem::{size_of,zeroed};
use std::ops::Range;
use std::ptr::{NonNull,null_mut};
use std::rc::{Rc, Weak};

const CELLS_PER_WINDOW:usize=1<<16;
type Window=[Cell<u64>;CELLS_PER_WINDOW];
const WORD_BYTES:usize=size_of::<Cell<u64>>();
const COMMIT:u32=0x1000;
const RESERVE:u32=0x2000;
const RELEASE:u32=0x8000;
const PRIVATE:u32=0x20000;
const NO_ACCESS:u32=1;
const READ_WRITE:u32=4;
const GUARD:u32=0x100;
// Temporary engineering bound, not a proposed Judge/OS cap.
const MAX_ARENA_BYTES:usize=64<<20;

#[repr(C)]
#[derive(Default)]
struct Region {
    base:usize, allocation:usize, allocation_protect:u32, partition:u16,
    bytes:usize, state:u32, protect:u32, kind:u32,
}
#[repr(C)]
struct Sys {
    processor:u32,page:u32,min:usize,max:usize,mask:usize,count:u32,
    processor_type:u32,allocation_granularity:u32,level:u16,revision:u16,
}
const _:()={
    assert!(size_of::<Region>()==48);
    assert!(size_of::<Sys>()==48);
    assert!(WORD_BYTES==8);
};
#[link(name="kernel32")]
unsafe extern "system"{
    fn GetNativeSystemInfo(out:*mut Sys);
    fn GetLastError()->u32;
    fn VirtualAlloc(at:*mut c_void,bytes:usize,kind:u32,protect:u32)->*mut c_void;
    fn VirtualFree(at:*mut c_void,bytes:usize,kind:u32)->i32;
    fn VirtualQuery(at:*const c_void,out:*mut Region,len:usize)->usize;
}
#[derive(Debug,PartialEq,Eq)]
pub(crate) enum SpanError {
    Geometry,
    Overflow,
    Bound,
    Publication,
    PendingRow,
    UnsupportedFarGrowth,
    CapacityLimit(Limit),
    AttemptFaulted,
    IndexStorage,
    WrongOwner,
    Retired,
    UnboundRow,
    TableLifecycle,
    Header,
    Uncommitted,
    Guard,
    Protection,
    DifferentAllocation,
    Region,
    Native(u32),
}
fn error()->SpanError{
    // SAFETY: obtains the current thread's native last-error code.
    SpanError::Native(unsafe{GetLastError()})
}
fn native_page()->Result<usize,SpanError>{
    // SAFETY: Sys is the measured repr(C) native integer-only record.
    let mut sys:Sys=unsafe{zeroed()};
    // SAFETY: sys is a live writable SYSTEM_INFO.
    unsafe{GetNativeSystemInfo(&mut sys)};
    let n=sys.page as usize;
    if n<WORD_BYTES || !n.is_power_of_two(){return Err(SpanError::Geometry)}
    Ok(n)
}
fn query(at:usize)->Result<Region,SpanError>{
    let mut r=Region::default();
    // SAFETY: the query does not read target memory; r is writable.
    let n=unsafe{VirtualQuery(std::ptr::without_provenance(at),&mut r,size_of::<Region>())};
    if n==0 {return Err(error())}
    if n!=size_of::<Region>(){return Err(SpanError::Region)}
    Ok(r)
}
fn round_up(n:usize,page:usize)->Result<usize,SpanError>{
    n.checked_add(page-1).map(|x|x&!(page-1)).ok_or(SpanError::Overflow)
}
fn cell_bytes(start:usize,len:usize)->Result<Range<usize>,SpanError>{
    let end=start.checked_add(len).ok_or(SpanError::Overflow)?;
    Ok(start.checked_mul(WORD_BYTES).ok_or(SpanError::Overflow)?
        ..end.checked_mul(WORD_BYTES).ok_or(SpanError::Overflow)?)
}

/// Owns one reservation. No Send/Sync implementation and no public raw pointer.
/// All access is checked against native protection. The production surface has
/// no hole creation, decommit, rebase, or page-protection mutator.
pub(crate) struct Arena {
    base:NonNull<u8>,
    logical:usize,
    capacity:usize,
    committed:usize,
    page:usize,
    _local:std::marker::PhantomData<Cell<()>>,
}
impl Arena {
    pub(crate) fn reserve(logical:usize)->Result<Self,SpanError>{
        if !logical.is_power_of_two(){return Err(SpanError::Geometry)}
        let page=native_page()?;
        let bytes=cell_bytes(logical,CELLS_PER_WINDOW)?.end;
        let capacity=round_up(bytes,page)?;
        if capacity>MAX_ARENA_BYTES || capacity>isize::MAX as usize {return Err(SpanError::Bound)}
        // SAFETY: dedicated private allocation with no permissible references yet.
        let p=unsafe{VirtualAlloc(null_mut(),capacity,RESERVE,NO_ACCESS)};
        let base=NonNull::new(p.cast::<u8>()).ok_or_else(error)?;
        if base.as_ptr().addr()%page!=0 || base.as_ptr().addr().checked_add(capacity).is_none(){
            // SAFETY: base is the sole owner of this new reservation.
            if unsafe{VirtualFree(base.as_ptr().cast(),0,RELEASE)}==0{ std::process::abort() }
            return Err(SpanError::Geometry);
        }
        Ok(Self{base,logical,capacity,committed:0,page,_local:std::marker::PhantomData})
    }

    pub(crate) fn capacity_cells(&self) -> usize {
        self.logical
    }

    pub(crate) fn native_commit_through(&mut self,exclusive_cell:usize)->Result<(),SpanError>{
        let target=round_up(exclusive_cell.checked_mul(WORD_BYTES).ok_or(SpanError::Overflow)?,self.page)?;
        if target>self.capacity{return Err(SpanError::Bound)}
        if target<=self.committed{return Ok(())}
        let offset=self.committed;
        let ptr=self.base.as_ptr().wrapping_add(offset);
        // SAFETY: exclusive owner; OS commits only contained pages. No outstanding
        // reference into self is possible through this safe method's mutable borrow.
        let installed=unsafe{VirtualAlloc(ptr.cast(),target-offset,COMMIT,READ_WRITE)};
        if installed.is_null(){return Err(error())}
        if installed.cast::<u8>()!=ptr{return Err(SpanError::Region)}
        // Verify before publishing, even after a reported successful native call.
        self.require_native(offset..target)?;
        self.committed=target;
        Ok(())
    }

    fn require_native(&self,requested:Range<usize>)->Result<(),SpanError>{
        if requested.start>requested.end || requested.end>self.capacity{return Err(SpanError::Bound)}
        let start=self.base.as_ptr().addr();
        let mut cur=start.checked_add(requested.start).ok_or(SpanError::Overflow)?;
        let end=start.checked_add(requested.end).ok_or(SpanError::Overflow)?;
        while cur<end {
            let r=query(cur)?;
            if r.allocation!=start{return Err(SpanError::DifferentAllocation)}
            if r.state!=COMMIT{return Err(SpanError::Uncommitted)}
            if r.protect&GUARD!=0{return Err(SpanError::Guard)}
            // Cell<u64> permits writes, so mere readable memory is insufficient.
            if r.protect!=READ_WRITE || r.kind!=PRIVATE{return Err(SpanError::Protection)}
            let next=r.base.checked_add(r.bytes).ok_or(SpanError::Overflow)?;
            if r.base>cur || next<=cur{return Err(SpanError::Region)}
            cur=next.min(end);
        }
        Ok(())
    }

    fn checked(&self,range:Range<usize>)->Result<(),SpanError>{
        if range.end>self.committed{
            return Err(if range.end>self.capacity{SpanError::Bound}else{SpanError::Uncommitted});
        }
        self.require_native(range)
    }

    pub(crate) fn with_window<T>(&self,first:usize,f:impl for<'a> FnOnce(&'a Window)->T)->Result<T,SpanError>{
        if first>=self.logical{return Err(SpanError::Bound)}
        let range=cell_bytes(first,CELLS_PER_WINDOW)?;
        self.checked(range.clone())?;
        // SAFETY: every byte is inside the same private read/write commitment,
        // initialized by the OS, aligned to Cell<u64> and lives until the borrow
        // ends. No protection mutator or other owner is available to safe code.
        let w=unsafe{&*self.base.as_ptr().add(range.start).cast::<Window>()};
        Ok(f(w))
    }

    pub(crate) fn with_all<T>(&self,f:impl for<'a> FnOnce(&'a [Cell<u64>])->T)->Result<T,SpanError>{
        self.with_range(0..self.logical,f)
    }

    /// The selected interval only. Logical bounds confer no memory access;
    /// native validation precedes any construction of a borrowed slice.
    pub(crate) fn with_range<T>(&self,wanted:Range<usize>,f:impl for<'a> FnOnce(&'a [Cell<u64>])->T)->Result<T,SpanError>{
        let cells=cell_range(self.logical,wanted).map_err(|_|SpanError::Bound)?;
        if cells.is_empty(){
            // Empty ranges don't refer to any memory, including cold end-of-arena.
            return Ok(f(&[]));
        }
        let bytes=cell_bytes(cells.start,cells.len())?;
        self.checked(bytes.clone())?;
        // SAFETY: the exact byte range was checked; all referenced Cell values
        // are initialized, writable and inside this exclusively owned mapping.
        let part=unsafe{
            std::slice::from_raw_parts(
                self.base.as_ptr().add(bytes.start).cast::<Cell<u64>>(),cells.len()
            )
        };
        Ok(f(part))
    }
    // Called only from the opaque native capability gate below.
    fn with_checked_big<T>(
        &self,
        v: Val,
        expected: Header,
        initialized: Range<usize>,
        f: impl for<'a> FnOnce(Header, &'a [Cell<u64>]) -> T,
    ) -> Result<T, SpanError> {
        let ready = cell_range(self.logical, initialized).map_err(|_| SpanError::Publication)?;
        if v.0 & 31 != Tag::Lit as u64 {
            return Err(SpanError::Header);
        }
        // Numerals have a row and a header immediately before the first limb.
        let first = v.payload();
        if first < 2 || first - 2 < ready.start || first >= ready.end {
            return Err(SpanError::Publication);
        }
        // Verify the one header word before constructing even that reference;
        // copy it before consulting or exposing any payload bytes.
        let header = self.with_range(first - 1..first, |w| Header(w[0].get()))?;
        let n = header.len();
        if header.0 != expected.0 || header.checked_kind() != Some(Kind::Big) || header.aux() != 0 || n == 0
            || n >= Header::MAX_PARTS - 1
        {
            return Err(SpanError::Header);
        }
        let end = extent_end(first, n).ok_or(SpanError::Overflow)?;
        if end > ready.end {
            return Err(SpanError::Publication);
        }
        // Logical readiness does not imply native page readiness. Check the
        // complete payload separately. Width/canonical checks are in this scope.
        self.with_range(first..end, |limbs| {
            if limbs.last().expect("nonempty header").get() == 0
                || (n == 1 && limbs[0].get() <= Val::MAX_NAT)
            {
                return Err(SpanError::Header);
            }
            Ok(f(header, limbs))
        })?
    }
}
impl Drop for Arena {
    fn drop(&mut self){
        // SAFETY: this is the original reservation base, all borrows ended.
        if unsafe{VirtualFree(self.base.as_ptr().cast(),0,RELEASE)}==0{
            std::process::abort();
        }
    }
}


/// A read-only view. Safe clients cannot overwrite a published header or limb.
pub(crate) struct WideLimbs<'a>(&'a [Cell<u64>]);
impl WideLimbs<'_> {
    pub(crate) fn len(&self) -> usize { self.0.len() }
    pub(crate) fn get(&self, at: usize) -> Option<u64> { self.0.get(at).map(Cell::get) }
}

/// No public fields or constructor. Weak identities keep their allocations
/// distinct even if a new owner later reserves exactly the same native address.
#[derive(Clone)]
pub(crate) struct LiveWide {
    identity: Rc<()>,
    owner: Weak<()>,
    generation: Weak<()>,
    start: usize,
    end: usize,
    value: Val,
    header: Header,
}

struct IndexedWide { row: u64, live: LiveWide }

// A single finalizer. Slot occurrences hold only copyable provenance; moving
// or duplicating an occurrence cannot finish a publication.
pub(crate) struct PendingId(Rc<PendingPublication>);
struct PendingPublication {
    identity: Rc<()>,
    owner: Weak<()>,
    generation: Weak<()>,
    start: usize,
    end: usize,
    value: Val,
    header: Header,
    row: u64,
    minted: OnceCell<LiveWide>,
    faulted: Cell<bool>,
}
#[derive(Clone)]
enum RowStamp {
    Live(LiveWide),
    Provisional(Rc<PendingPublication>),
}
impl RowStamp {
    fn live_if_minted(&self) -> Option<&LiveWide> {
        match self {
            Self::Live(live) => Some(live),
            Self::Provisional(pending) => pending.minted.get(),
        }
    }

    fn live_for_read(&self, heap: &WideHeap) -> Result<&LiveWide, SpanError> {
        if let Self::Provisional(pending) = self {
            // Also reject abandoned/faulted/retired/foreign provenance before
            // the lookup can query the native heap header or payload.
            heap.require_origin(&pending.owner, &pending.generation)?;
            if pending.faulted.get() { return Err(SpanError::AttemptFaulted) }
        }
        self.live_if_minted().ok_or(SpanError::PendingRow)
    }
}

pub(crate) enum InternedWide {
    Fresh(LiveWide),
    Reused(LiveWide),
}

/// A small canonical-Big-only native heap. Its ordered hint buckets are not
/// the trusted Machine's near/hot/far tables. Startup still refuses any native Judge.
pub(crate) struct WideHeap {
    arena: Arena,
    owner: Rc<()>,
    generation: Rc<()>,
    top: usize,
    pending: Option<Rc<PendingPublication>>,
    index: BTreeMap<u64, Vec<IndexedWide>>,
}
impl WideHeap {
    pub(crate) fn reserve(capacity: usize) -> Result<Self, SpanError> {
        Ok(Self { arena: Arena::reserve(capacity)?, owner: Rc::new(()), generation: Rc::new(()), top: 0, pending: None, index: BTreeMap::new() })
    }

    fn prepare_big(&mut self, limbs: &[u64]) -> Result<PendingId, SpanError> {
        self.check_attempt_live()?;
        if self.pending.is_some() { return Err(SpanError::PendingRow) }
        let count = used_limb_count(limbs.iter().copied());
        if limbs.len() >= Header::MAX_PARTS || count == 0 || count >= Header::MAX_PARTS - 1
            || (count == 1 && limbs[0] <= Val::MAX_NAT)
        {
            return Err(SpanError::Header);
        }
        let at = wide_limb_start(self.top).ok_or(SpanError::Overflow)?;
        let end = extent_end(at, count).ok_or(SpanError::Overflow)?;
        let start = self.top;
        cell_range(self.arena.capacity_cells(), start..end).map_err(|_| SpanError::Bound)?;
        let value = Val::object(at, Tag::Lit, 0);
        let header = Header::new(Kind::Big, count, 0);

        let hash = mix(limbs_mixed(&limbs[..count], |w| *w), header.0);
        let row = hash & (!0_u64 << PLACE) | at as u64;
        let pending = Rc::new(PendingPublication {
            identity: Rc::new(()),
            owner: Rc::downgrade(&self.owner),
            generation: Rc::downgrade(&self.generation),
            start, end, value, header, row, minted: OnceCell::new(), faulted: Cell::new(false),
        });
        self.arena.native_commit_through(end)?;
        // Commit/readiness gates, then initialize the actual payload only.
        // The old top and metadata are still unchanged, and there is no live ID.
        self.arena.with_range(start..end, |cells| {
            cells[at-start..].iter().zip(limbs.iter()).for_each(|(cell, word)| cell.set(*word));
        })?;
        self.pending = Some(pending.clone());
        Ok(PendingId(pending))
    }

    fn require_origin(&self, owner: &Weak<()>, generation: &Weak<()>) -> Result<(), SpanError> {
        let owner = owner.upgrade().ok_or(SpanError::Retired)?;
        if !Rc::ptr_eq(&owner, &self.owner) {
            return Err(SpanError::WrongOwner);
        }
        let generation = generation.upgrade().ok_or(SpanError::Retired)?;
        if !Rc::ptr_eq(&generation, &self.generation) {
            return Err(SpanError::Retired);
        }
        Ok(())
    }

    fn check_attempt_live(&self) -> Result<(), SpanError> {
        if self.pending.as_ref().is_some_and(|p| p.faulted.get()) {
            return Err(SpanError::AttemptFaulted);
        }
        Ok(())
    }

    fn require_pending(&self, id: &PendingId) -> Result<(), SpanError> {
        let p = &id.0;
        self.require_origin(&p.owner, &p.generation)?;
        if !self.pending.as_ref().is_some_and(|held| Rc::ptr_eq(held, p))
            || p.start != self.top || p.minted.get().is_some()
        {
            return Err(SpanError::Publication);
        }
        self.check_attempt_live()
    }

    fn publish_prepared(&mut self, id: PendingId) -> Result<LiveWide, SpanError> {
        self.require_pending(&id)?;
        let PendingId(p) = id;
        let at = p.value.payload();
        self.arena.with_range(p.start..p.end, |cells| {
            finish_fresh_metadata(p.start, at, p.header.0, |index, word| cells[index-p.start].set(word));
        })?;
        self.top = p.end;
        let live = LiveWide {
            identity: p.identity.clone(),
            owner: p.owner.clone(),
            generation: p.generation.clone(),
            start: p.start, end: p.end, value: p.value, header: p.header,
        };
        // Empty before the stores; no independent finalizer, callback, thread
        // or fallible allocation can interleave. One store resolves all slots.
        assert!(p.minted.set(live.clone()).is_ok());
        self.pending = None;
        Ok(live)
    }

    fn require_current(&self, live: &LiveWide) -> Result<(), SpanError> {
        self.require_origin(&live.owner, &live.generation)?;
        if live.end > self.top { return Err(SpanError::Publication) }
        Ok(())
    }

    pub(crate) fn with_live_wide<T>(
        &self, live: &LiveWide, f: impl for<'a> FnOnce(WideLimbs<'a>) -> T,
    ) -> Result<T, SpanError> {
        self.require_current(live)?;
        self.check_attempt_live()?;
        self.arena.with_checked_big(live.value,live.header,live.start..live.end,|_, cells| f(WideLimbs(cells)))
    }

    /// A row is just an offer, never authority to dereference an offset.
    /// Reject inconsistent/foreign/retired entries before native header reads.
    fn indexed_same(
        &self, row: &IndexedWide, hash: u64, header: Header, parts: &[u64],
    ) -> Result<bool, SpanError> {
        self.indexed_same_with_mask(row, !0_u64 << 51, hash, header, parts)
    }

    fn indexed_same_with_mask(
        &self, row: &IndexedWide, hint: u64, hash: u64, header: Header, parts: &[u64],
    ) -> Result<bool, SpanError> {
        self.require_current(&row.live)?;
        let hash_mask = !0_u64 << PLACE;
        if (row.row & !hash_mask) as usize != row.live.value.payload() {
            return Err(SpanError::Publication);
        }
        if !matching_row_hint(row.row, hint, hash) || row.live.header.0 != header.0 {
            return Ok(false);
        }
        // The record header is only a quick check. Verify current native
        // header equality and all limb pages before examining actual limb bits.
        self.arena.with_checked_big(row.live.value,row.live.header,row.live.start..row.live.end,
            |seen, cells| seen.0 == header.0 && matching_parts(cells.iter().map(Cell::get),parts.iter().copied()))
    }

    pub(crate) fn intern_big(&mut self, limbs: &[u64]) -> Result<InternedWide, SpanError> {
        self.check_attempt_live()?;
        if self.pending.is_some() { return Err(SpanError::PendingRow) }
        let n = used_limb_count(limbs.iter().copied());
        if limbs.len() >= Header::MAX_PARTS || n == 0 || n >= Header::MAX_PARTS - 1
            || (n == 1 && limbs[0] <= Val::MAX_NAT)
        {
            return Err(SpanError::Header);
        }
        let normalized = &limbs[..n];
        let header = Header::new(Kind::Big, n, 0);
        let hash = mix(limbs_mixed(normalized, |w| *w), header.0);
        let hint = !0_u64 << 51;
        let hash_mask = !0_u64 << PLACE;
        let key = hash & hint;
        if let Some(bucket) = self.index.get(&key) {
            for row in bucket {
                if self.indexed_same(row, hash, header, normalized)? {
                    return Ok(InternedWide::Reused(row.live.clone()));
                }
            }
        }
        let pending = self.prepare_big(normalized)?;
        self.index.entry(key).or_default().try_reserve(1).map_err(|_| SpanError::IndexStorage)?;
        let live = self.publish_prepared(pending)?;
        let row = hash & hash_mask | live.value.payload() as u64;
        self.index.get_mut(&key).expect("prepared duplicate bucket")
            .push(IndexedWide { row, live: live.clone() });
        Ok(InternedWide::Fresh(live))
    }

    /// Logical bulk retirement (not OS decommit). All old handles are revoked
    /// before positions can be reused, including when the address stays equal.
    /// The exclusive borrow forbids an outstanding scoped native read.
    pub(crate) fn retire_generation(&mut self) {
        self.generation = Rc::new(());
        self.pending = None;
        self.index.clear();
        self.top = 0;
    }
}

// Selected Machine heap accounting only. Keep it separate from actual
// Win32 commit charge; nothing in a readable rest credit decommits a page.
const RESET_AHEAD: usize = 1 << 17;
const RESET_USUAL: usize = 1 << 17;
const RESET_IDLE: usize = 1 << 25;

#[derive(Debug)]
struct HeapReadiness {
    logical: usize,
    idle: usize,
    limit: usize,
}

#[derive(Debug)]
struct HeapRestPlan {
    phases: [Range<usize>;2],
    row_caps: [u32;2],
    idle_after: usize,
}

struct OldRestCell<'a> {
    address_before: usize,
    value_before: u64,
    cell: &'a Cell<u64>,
}

impl HeapReadiness {
    fn begin_for_explicit_limit(limit: usize) -> Result<Self, SpanError> {
        if limit < RESET_AHEAD { return Err(SpanError::Bound) }
        Ok(Self { logical: RESET_AHEAD, idle: 0, limit })
    }

    // Same logical preload frontier used by original Machine::more_room.
    // Actual selected placements supply end; this neither covers task meter
    // accounting nor claims those pages have been committed on Windows.
    fn note_prepared(&mut self, end: usize) -> Result<(), SpanError> {
        if end > self.limit { return Err(SpanError::Bound) }
        if end > self.logical {
            self.logical = end.checked_add((end / 2).clamp(RESET_AHEAD / 16, RESET_AHEAD))
                .ok_or(SpanError::Overflow)?.min(self.limit);
        }
        Ok(())
    }

    fn one_release(top: usize, committed: usize, idle: usize) -> Result<(Range<usize>,usize),SpanError> {
        if top > committed { return Err(SpanError::Bound) }
        let needed = top.checked_mul(4).ok_or(SpanError::Overflow)? > committed;
        let idle = if needed { 0 } else { idle.saturating_add(top) };
        let words = if idle > RESET_IDLE { RESET_USUAL } else { RESET_IDLE };
        Ok((words.min(committed)..committed, idle))
    }

    fn rest_plan(&self, top: usize) -> Result<HeapRestPlan,SpanError> {
        let (first, idle_mid) = Self::one_release(top, self.logical, self.idle)?;
        let (second, idle_after) = Self::one_release(0, first.start, RESET_IDLE + 1)?;
        let cap = |idle| if idle > RESET_IDLE { 16 } else { 20 };
        Ok(HeapRestPlan { phases: [first,second], row_caps: [cap(idle_mid),cap(idle_after)], idle_after })
    }
}

impl WideHeap {
    fn rest_readable_while_observing<R>(
        &mut self, ledger: &mut HeapReadiness, probe: usize,
        observe: impl for<'a> FnOnce(HeapRestPlan, &'a [Cell<u64>], OldRestCell<'a>) -> R,
    ) -> Result<R, SpanError> {
        self.check_attempt_live()?;
        if self.pending.is_some() { return Err(SpanError::PendingRow) }
        let plan = ledger.rest_plan(self.top)?;
        let from = plan.phases[1].start;
        let to = plan.phases[0].end;
        if !(from..to).contains(&probe) { return Err(SpanError::Bound) }
        let fresh_generation = Rc::new(());
        let arena = &self.arena;
        let (generation, index, top) = (&mut self.generation, &mut self.index, &mut self.top);
        arena.with_range(from..to, |committed| {
            // Important: this typed raw Cell is formed BEFORE the scrub and
            // stays borrowed until observe reads it. Not a live object token.
            let cell = &committed[probe-from];
            let old = OldRestCell { address_before: std::ptr::from_ref(cell).addr(),
                value_before: cell.get(), cell };
            // No caller can open a live-object view through the exclusive
            // owner phase. Revoke before the first write; the observer only
            // receives these checked, local Cells, after the full scrub.
            *generation = fresh_generation;
            index.clear();
            *top = 0;
            for span in &plan.phases {
                for w in &committed[span.start-from..span.end-from] { w.set(0); }
            }
            ledger.logical = from;
            ledger.idle = plan.idle_after;
            observe(plan, committed, old)
        })
    }
}

/// A measured Machine-shaped native row table. Numeric offsets are not
/// ownership. Every nonzero row has a same-slot capability stamp.
struct RoutedRows {
    cells: Arena,
    stamps: Vec<Option<RowStamp>>,
    bits: u32,
    most: u32,
    taken: usize,
}
impl RoutedRows {
    fn with_first_bits(bits: u32) -> Result<Self, SpanError> {
        if !(10..=16).contains(&bits) { return Err(SpanError::TableLifecycle) }
        let rows = 1usize << bits;
        let mut cells = Arena::reserve(rows)?;
        cells.native_commit_through(rows)?;
        Ok(Self { cells, stamps: vec![None; rows], bits, most: bits, taken: 0 })
    }

    fn read(&self, slot: usize) -> Result<u64, SpanError> {
        self.cells.with_range(slot..slot+1, |p| p[0].get())
    }

    fn puts_stamp(&mut self, slot: usize, hash: u64, live: &LiveWide) -> Result<(), SpanError> {
        let row = hash & (!0_u64 << PLACE) | live.value.payload() as u64;
        self.puts_row(slot, row, RowStamp::Live(live.clone()))
    }

    fn puts_row(&mut self, slot: usize, row: u64, stamp: RowStamp) -> Result<(), SpanError> {
        self.puts_row_up_to(slot, row, stamp, (1 << (self.bits - 1)) - 1)
    }

    fn puts_row_up_to(&mut self, slot: usize, row: u64, stamp: RowStamp, max_taken: usize) -> Result<(), SpanError> {
        // The original cannot continue past its configured table geometry.
        // Full-window resize/clear remains unported in this native adapter.
        if slot >= self.stamps.len() || self.taken + 1 > max_taken {
            return Err(SpanError::TableLifecycle);
        }
        if row == 0 || self.read(slot)? != 0 || self.stamps[slot].is_some() {
            return Err(SpanError::UnboundRow);
        }
        self.cells.with_range(slot..slot+1, |p| p[0].set(row))?;
        self.stamps[slot] = Some(stamp);
        self.taken += 1;
        Ok(())
    }

    /// Treat the incoming promotion as occupying its real old slot before
    /// scanning, exactly as Linux put-then-grow does. Nothing changes in the
    /// old table until this method returns a fully checked replacement.
    fn grow_with_pending(
        &self, heap: &WideHeap, slot: usize, hash: u64, incoming: &LiveWide,
    ) -> Result<Self, SpanError> {
        if slot >= self.stamps.len() || self.taken + 1 != 1usize << (self.bits - 1) {
            return Err(SpanError::TableLifecycle);
        }
        let snapshot = self.cells.with_range(0..self.stamps.len(), |r| {
            r.iter().map(Cell::get).collect::<Vec<_>>()
        })?;
        if snapshot[slot] != 0 || self.stamps[slot].is_some() {
            return Err(SpanError::UnboundRow);
        }
        let hash_mask = !0_u64 << PLACE;
        let row_for = |live: &LiveWide| -> Result<u64, SpanError> {
            let h = heap.with_live_wide(live, |p| mix(limbs_mixed(p.0,Cell::get),live.header.0))?;
            Ok(h & hash_mask | live.value.payload() as u64)
        };
        let pending_word = row_for(incoming)?;
        if pending_word & hash_mask != hash & hash_mask {
            return Err(SpanError::UnboundRow);
        }
        let mut ordered = Vec::new();
        for (i,r) in snapshot.into_iter().enumerate() {
            if i == slot {
                ordered.push((pending_word,incoming.clone()));
            } else if r != 0 {
                let live = self.stamps[i].as_ref().ok_or(SpanError::UnboundRow)?.live_for_read(heap)?;
                // Validate actual generation, complete live object and raw
                // hash/offset association before allocating the new table.
                if row_for(live)? != r { return Err(SpanError::UnboundRow) }
                ordered.push((r,live.clone()));
            } else if self.stamps[i].is_some() {
                return Err(SpanError::UnboundRow);
            }
        }
        if ordered.len() != self.taken + 1 { return Err(SpanError::UnboundRow) }
        let mut next = Self::with_first_bits(grown_table_bits(self.bits))?;
        for (r,live) in ordered {
            let slot = rehash_vacancy(next.bits,r,|at| next.read(at).map(|v|v == 0))?;
            next.puts_stamp(slot,r,&live)?;
        }
        Ok(next)
    }

    fn find(
        &self, heap: &WideHeap, h: u64, header: Header, parts: &[u64],
    ) -> Result<Result<LiveWide, usize>, SpanError> {
        heap.check_attempt_live()?;
        find_in_table(
            self.bits, h, |slot| self.read(slot),
            |slot, row| {
                let stamp = self.stamps[slot].as_ref().ok_or(SpanError::UnboundRow)?;
                let live = stamp.live_for_read(heap)?;
                let item = IndexedWide { row, live: live.clone() };
                if heap.indexed_same_with_mask(&item, !0_u64 << PLACE, h, header, parts)? {
                    Ok(Some(item.live))
                } else {
                    Ok(None)
                }
            },
        )
    }
}

/// Adapter for the original routing policy, not a native Machine. This
/// supports current committed slots and promotion below a resize threshold.
pub(crate) struct RoutedWideTables {
    near: RoutedRows,
    hot: RoutedRows,
    far: RoutedRows,
    met: usize,
}
impl RoutedWideTables {
    pub(crate) fn first_size() -> Result<Self, SpanError> {
        let make = || RoutedRows::with_first_bits(10);
        Ok(Self { near: make()?, hot: make()?, far: make()?, met: 0 })
    }
    fn rows(&self, tier: Tier) -> &RoutedRows {
        match tier { Tier::Near=>&self.near, Tier::Hot=>&self.hot, Tier::Far=>&self.far }
    }
    fn rows_mut(&mut self, tier: Tier) -> &mut RoutedRows {
        match tier { Tier::Near=>&mut self.near, Tier::Hot=>&mut self.hot, Tier::Far=>&mut self.far }
    }

    // The original table vacancy walk but *not* an object lookup. The caller
    // chooses retention and migration order; this only transports one row.
    fn stage_pending_near(&mut self, heap: &WideHeap, id: &PendingId) -> Result<usize, SpanError> {
        heap.require_pending(id)?;
        let row = id.0.row;
        let slot = rehash_vacancy(self.near.bits, row, |at| self.near.read(at).map(|v| v == 0))?;
        self.near.puts_row(slot, row, RowStamp::Provisional(id.0.clone()))?;
        Ok(slot)
    }

    fn copy_pending_from_near(
        &mut self, heap: &WideHeap, id: &PendingId, old_slot: usize,
    ) -> Result<usize, SpanError> {
        heap.require_pending(id)?;
        match self.near.stamps.get(old_slot).and_then(Option::as_ref) {
            Some(RowStamp::Provisional(p)) if Rc::ptr_eq(p, &id.0) => {},
            _ => return Err(SpanError::UnboundRow),
        }
        let row = self.near.read(old_slot)?;
        if row != id.0.row { return Err(SpanError::UnboundRow) }
        let slot = rehash_vacancy(self.far.bits, row, |at| self.far.read(at).map(|v| v == 0))?;
        self.far.puts_row(slot, row, RowStamp::Provisional(id.0.clone()))?;
        Ok(slot)
    }

    pub(crate) fn index_live(
        &mut self, heap: &WideHeap, tier: Tier, live: &LiveWide,
    ) -> Result<usize, SpanError> {
        let h = heap.with_live_wide(live, |w| mix(limbs_mixed(w.0, Cell::get), live.header.0))?;
        let parts = heap.with_live_wide(live, |w| w.0.iter().map(Cell::get).collect::<Vec<_>>())?;
        let table = self.rows_mut(tier);
        match table.find(heap, h, live.header, &parts)? {
            Ok(known) => {
                table.stamps.iter().position(|entry| {
                    entry.as_ref().and_then(RowStamp::live_if_minted)
                        .is_some_and(|v| Rc::ptr_eq(&v.identity,&known.identity))
                }).ok_or(SpanError::UnboundRow)
            },
            Err(slot) => {
                table.puts_stamp(slot,h,live)?;
                Ok(slot)
            }
        }
    }

    pub(crate) fn lookup(
        &mut self, heap: &WideHeap, first: u64, youngest: usize, born: usize,
        parts: &[u64], mut visit: impl FnMut(Tier),
    ) -> Result<Result<LiveWide, usize>, SpanError> {
        let n=used_limb_count(parts.iter().copied());
        if n == 0 || n >= Header::MAX_PARTS - 1
            || (n == 1 && parts[0] <= Val::MAX_NAT) {
            return Err(SpanError::Header);
        }
        let parts = &parts[..n];
        let header = Header::new(Kind::Big,n,0);
        let h = mix(limbs_mixed(parts,|w|*w),header.0);
        let decision = route_tables(first,youngest,born,h,|tier| {
            visit(tier);
            self.rows(tier).find(heap,h,header,parts)
        })?;
        if let (Ok(live), Some(slot)) = (&decision.result,decision.promote_hot) {
            if self.hot.taken + 1 == 1usize << (self.hot.bits - 1) {
                let next = self.hot.grow_with_pending(heap,slot,h,live)?;
                // No scoped slices survive grow_with_pending. Exchange the
                // owner only after full rehash, then release the old mapping.
                let old = std::mem::replace(&mut self.hot,next);
                drop(old);
            } else {
                self.hot.puts_stamp(slot,h,live)?;
            }
            self.met += 1;
        }
        Ok(decision.result)
    }
}

// This opt-in adapter implements only the measured Big-only
// cohort geometry. It is not Machine, the adaptive policy or a retry state.
const COHORT: usize = 1 << 13;
const FAR_SLOTS: usize = 1 << 16;
const LOW_NEAR_SLOTS: usize = 1 << 14;
// Pinned original Machine::first_over/LASTS, only for the canonical Big gate.
const BIG_LASTS: u64 = 1 << 48;

type FarOccurrence = (u64, RowStamp);

pub(crate) struct LowUseFar {
    near: RoutedRows,
    far: RoutedRows,
    kept: Vec<(u64, LiveWide)>,
    deferred: Option<LiveWide>,
    held: usize,
    met: usize,
    born: usize,
}

impl LowUseFar {
    fn minimum() -> Result<Self, SpanError> {
        Self::with_far_capacity(FAR_SLOTS)
    }

    fn with_far_capacity(far_capacity: usize) -> Result<Self, SpanError> {
        if ![FAR_SLOTS, 2 * FAR_SLOTS].contains(&far_capacity) { return Err(SpanError::TableLifecycle) }
        let mut near = RoutedRows::with_first_bits(14)?;
        // Fully prepared numerical storage; old logical first-size prefix
        // still grows 10 -> 12 -> 14 in the original occupancy order.
        near.bits = 10;
        near.most = 10;
        let mut cells = Arena::reserve(far_capacity)?;
        cells.native_commit_through(FAR_SLOTS)?;
        let far = RoutedRows { cells, stamps: vec![None; FAR_SLOTS], bits: 16, most: 16, taken: 0 };
        Ok(Self { near, far, kept: Vec::new(), deferred: None, held: 0, met: 0, born: 0 })
    }

    fn insert_at_near(&mut self, heap: &WideHeap, id: &PendingId) -> Result<(), SpanError> {
        heap.require_pending(id)?;
        let word = id.0.row;
        let slot = rehash_vacancy(self.near.bits, word, |at| self.near.read(at).map(|v| v == 0))?;
        let limit = 1 << (self.near.bits - 1);
        self.near.puts_row_up_to(slot, word, RowStamp::Provisional(id.0.clone()), limit)?;
        if self.near.bits < 14 && self.near.taken == limit {
            let bits = grown_table_bits(self.near.bits);
            let mut new: Vec<Option<FarOccurrence>> = vec![None; LOW_NEAR_SLOTS];
            for (row, stamp) in Self::snapshot(&self.near, heap, id)?.into_iter().flatten() {
                let slot = rehash_vacancy(bits, row, |at| Ok::<_,SpanError>(new[at].is_none()))?;
                if slot >= 1 << bits { return Err(SpanError::UnboundRow) }
                new[slot] = Some((row, stamp));
            }
            self.near.cells.with_range(0..1 << bits, |cells| {
                for (cell, entry) in cells.iter().zip(&new) {
                    cell.set(entry.as_ref().map_or(0, |r| r.0));
                }
            })?;
            for (src, dest) in new.into_iter().zip(&mut self.near.stamps) {
                *dest = src.map(|it| it.1);
            }
            self.near.bits = bits;
            self.near.most = self.near.most.max(bits);
        }
        Ok(())
    }

    fn canonical(heap: &WideHeap, live: &LiveWide) -> Result<(u64, Vec<u64>), SpanError> {
        heap.with_live_wide(live, |w| {
            let hash = mix(limbs_mixed(w.0, Cell::get), live.header.0);
            (hash, w.0.iter().map(Cell::get).collect())
        })
    }

    fn check_hit(heap: &WideHeap, which: &RoutedRows, live: &LiveWide) -> Result<(), SpanError> {
        let (hash, parts) = Self::canonical(heap, live)?;
        match which.find(heap, hash, live.header, &parts)? {
            Ok(found) if Rc::ptr_eq(&found.identity, &live.identity) => Ok(()),
            _ => Err(SpanError::UnboundRow),
        }
    }

    fn keep_existing(&mut self, heap: &WideHeap, live: &LiveWide) -> Result<(), SpanError> {
        // Only the known-old/already-in-far Big case. It keeps a row without
        // inserting a new old row or incrementing held, as original lasts does.
        if live.value.payload() >= self.born { return Err(SpanError::TableLifecycle) }
        Self::check_hit(heap, &self.far, live)?;
        if !self.kept.iter().any(|(_, k)| Rc::ptr_eq(&k.identity, &live.identity)) {
            let h = heap.with_live_wide(live, |w| mix(limbs_mixed(w.0, Cell::get), live.header.0))?;
            self.kept.push((h & (!0_u64 << PLACE) | live.value.payload() as u64, live.clone()));
        }
        Ok(())
    }

    fn defer_current(&mut self, heap: &WideHeap, live: &LiveWide) -> Result<(), SpanError> {
        if self.deferred.is_some() || live.value.payload() < self.born {
            return Err(SpanError::TableLifecycle);
        }
        Self::check_hit(heap, &self.near, live)?;
        self.deferred = Some(live.clone());
        Ok(())
    }

    fn far_hit(&mut self, heap: &WideHeap, live: &LiveWide) -> Result<(), SpanError> {
        Self::check_hit(heap, &self.far, live)?;
        self.met = self.met.checked_add(1).ok_or(SpanError::Overflow)?;
        Ok(())
    }

    fn snapshot(table: &RoutedRows, heap: &WideHeap, id: &PendingId) -> Result<Vec<Option<FarOccurrence>>, SpanError> {
        let words = table.cells.with_range(0..table.stamps.len(), |p| p.iter().map(Cell::get).collect::<Vec<_>>())?;
        let mut occupied = 0;
        let mut out = Vec::with_capacity(words.len());
        for (word, stamp) in words.into_iter().zip(&table.stamps) {
            match (word, stamp) {
                (0, None) => out.push(None),
                (0, Some(_)) | (_, None) => return Err(SpanError::UnboundRow),
                (row, Some(stamp)) => {
                    let expected = match stamp {
                        RowStamp::Provisional(p) if p.minted.get().is_none() => {
                            heap.require_pending(id)?;
                            if !Rc::ptr_eq(p, &id.0) { return Err(SpanError::UnboundRow) }
                            p.row
                        }
                        _ => {
                            let live = stamp.live_for_read(heap)?;
                            let h = heap.with_live_wide(live, |w| mix(limbs_mixed(w.0, Cell::get), live.header.0))?;
                            h & (!0_u64 << PLACE) | live.value.payload() as u64
                        }
                    };
                    if row != expected { return Err(SpanError::UnboundRow) }
                    out.push(Some((row, stamp.clone())));
                    occupied += 1;
                }
            }
        }
        if occupied != table.taken { return Err(SpanError::UnboundRow) }
        Ok(out)
    }

    // Measured high-use keep: one live current-cohort Big, not already
    // retained. No nested far retention can run for this restricted case.
    fn retain_high_use_deferred(&mut self, heap: &mut WideHeap) -> Result<(), SpanError> {
        if !self.kept.is_empty() { return Err(SpanError::UnsupportedFarGrowth) }
        let outer = self.deferred.as_ref().ok_or(SpanError::UnsupportedFarGrowth)?;
        let at = outer.value.payload().checked_sub(2).ok_or(SpanError::Overflow)?;
        if at != outer.start || outer.value.payload() < self.born {
            return Err(SpanError::UnsupportedFarGrowth);
        }
        let h = heap.with_live_wide(outer, |w| mix(limbs_mixed(w.0, Cell::get), outer.header.0))?;
        let row = h & (!0_u64 << PLACE) | outer.value.payload() as u64;
        if row == 0 { return Err(SpanError::UnboundRow) }
        self.kept.try_reserve(1).map_err(|_| SpanError::IndexStorage)?;
        let prior = heap.arena.with_range(at..at+1, |slot| slot[0].get())?;
        if prior & BIG_LASTS != 0 { return Err(SpanError::UnsupportedFarGrowth) }
        heap.arena.with_range(at..at+1, |slot| {
            let outer = self.deferred.take().expect("checked deferred Big");
            slot[0].set(prior | BIG_LASTS);
            self.kept.push((row, outer));
            self.met = 0;
        })?;
        Ok(())
    }

    fn add_in_order(
        slots: &mut [Option<FarOccurrence>], bits: u32, rows: impl Iterator<Item=FarOccurrence>,
    ) -> Result<(), SpanError> {
        for (row, stamp) in rows {
            let at = rehash_vacancy(bits, row, |slot| Ok::<_,SpanError>(slots[slot].is_none()))?;
            let Some(slot) = slots.get_mut(at) else { return Err(SpanError::UnboundRow) };
            if row == 0 || slot.is_some() { return Err(SpanError::UnboundRow) }
            *slot = Some((row, stamp));
        }
        Ok(())
    }

    fn install_high_far(&mut self, heap: &WideHeap, id: &PendingId, bits: u32) -> Result<(), SpanError> {
        let requested = 1usize << bits;
        let old = Self::snapshot(&self.far, heap, id)?;
        if old.iter().flatten().any(|(_, s)| s.live_if_minted().is_none()) {
            return Err(SpanError::UnboundRow);
        }
        let mut grown = vec![None; requested];
        Self::add_in_order(&mut grown, bits, old.into_iter().flatten())?;
        let mut stamps = Vec::new();
        stamps.try_reserve_exact(requested).map_err(|_| SpanError::IndexStorage)?;
        // Actual same-allocation growth, no slice survives the exclusive
        // native call. Until readiness succeeds no grown metadata is exposed.
        self.far.cells.native_commit_through(requested)?;
        self.far.cells.with_range(0..requested, |words| {
            for (cell, entry) in words.iter().zip(&grown) {
                cell.set(entry.as_ref().map_or(0, |row| row.0));
            }
        })?;
        stamps.extend(grown.into_iter().map(|slot| slot.map(|row| row.1)));
        self.far.stamps = stamps;
        self.far.bits = bits;
        self.far.most = self.far.most.max(bits);
        Ok(())
    }

    fn copy_after_high_grow(&mut self, heap: &WideHeap, id: &PendingId) -> Result<[u64;16], SpanError> {
        let near = Self::snapshot(&self.near, heap, id)?;
        let dense = near.into_iter().flatten().collect::<Vec<_>>();
        if dense.len() != COHORT
            || dense.iter().filter(|(_, s)| matches!(s, RowStamp::Provisional(p)
                if Rc::ptr_eq(p, &id.0) && p.minted.get().is_none())).count() != 1
        { return Err(SpanError::UnboundRow) }
        let tail = self.near.cells.with_range(COHORT..COHORT+16, |cells|
            std::array::from_fn(|n| cells[n].get()))?;
        let bits = self.far.bits;
        let mut grown = Self::snapshot(&self.far, heap, id)?;
        Self::add_in_order(&mut grown, bits, dense.into_iter())?;

        self.near.cells.with_range(0..LOW_NEAR_SLOTS, |near| {
            self.far.cells.with_range(0..grown.len(), |far| {
                for (cell, entry) in far.iter().zip(&grown) {
                    cell.set(entry.as_ref().map_or(0, |r| r.0));
                }
                for cell in near { cell.set(0); }
            })
        })??;
        for (stamp, row) in self.far.stamps.iter_mut().zip(grown) {
            *stamp = row.map(|r| r.1);
        }
        self.near.stamps.fill(None);
        self.near.taken = 0;
        self.far.taken += COHORT;
        self.born = id.0.end;
        Ok(tail)
    }

    fn pass_pinned_high_use(&mut self, heap: &mut WideHeap, id: &PendingId) -> Result<[u64;16], SpanError> {
        let next_bits = grown_table_bits(self.far.bits);
        let requested = 1usize.checked_shl(next_bits).ok_or(SpanError::Overflow)?;
        if next_bits != 17 { return Err(SpanError::UnsupportedFarGrowth) }
        self.retain_high_use_deferred(heap)?;
        let outcome = if requested > self.far.cells.capacity_cells() {
            Err(SpanError::CapacityLimit(Limit::Memory))
        } else {
            // Original growth is installed *before* near preparation. A
            // later native failure leaves that stage installed, not rolled
            // back, and still cannot publish the candidate.
            self.install_high_far(heap, id, next_bits).and_then(|()|
                self.copy_after_high_grow(heap, id))
        };
        if outcome.is_err() { id.0.faulted.set(true) }
        outcome
    }

    fn pass_pinned(&mut self, heap: &mut WideHeap, id: &PendingId) -> Result<[u64;16], SpanError> {
        heap.require_pending(id)?;
        if self.near.bits != 14 || self.near.taken != COHORT || self.held != 0 || self.far.taken > FAR_SLOTS / 2
            || self.far.taken % COHORT != 0
        { return Err(SpanError::TableLifecycle) }

        let rebuild = self.far.taken == FAR_SLOTS / 2;
        if rebuild && self.met > self.far.taken / 256 {
            return self.pass_pinned_high_use(heap, id);
        }
        let mut kept = self.kept.clone();
        if let Some(live) = &self.deferred {
            if !rebuild { return Err(SpanError::TableLifecycle) }
            if !kept.iter().any(|(_, v)| Rc::ptr_eq(&v.identity, &live.identity)) {
                let h = heap.with_live_wide(live, |w| mix(limbs_mixed(w.0, Cell::get), live.header.0))?;
                kept.push((h & (!0_u64 << PLACE) | live.value.payload() as u64, live.clone()));
            }
        }
        if rebuild && (kept.is_empty() || kept.len() > (FAR_SLOTS - (2 << 14)) / 4) {
            return Err(SpanError::TableLifecycle);
        }
        let existing_far = Self::snapshot(&self.far, heap, id)?;
        let near = Self::snapshot(&self.near, heap, id)?;
        let dense: Vec<_> = near.into_iter().flatten().collect();
        if dense.len() != COHORT
            || dense.iter().filter(|(_, s)| matches!(s, RowStamp::Provisional(p)
                if Rc::ptr_eq(p, &id.0) && p.minted.get().is_none())).count() != 1
        { return Err(SpanError::UnboundRow) }

        // Original lookahead reads the checked mapped near tail *after* the
        // dense prefix was compacted. The cache intrinsic is not used here:
        // its checked numerical lookahead is recorded, not treated as rows.
        let tail = self.near.cells.with_range(COHORT..COHORT+16, |w|
            std::array::from_fn(|n| w[n].get()))?;
        let mut slots = if rebuild { vec![None; FAR_SLOTS] } else { existing_far };
        let mut taken = if rebuild { 0 } else { self.far.taken };
        let mut insert = |row: u64, stamp: RowStamp| -> Result<(), SpanError> {
            let at = rehash_vacancy(16, row, |s| Ok::<_,SpanError>(slots[s].is_none()))?;
            if at >= FAR_SLOTS || row == 0 { return Err(SpanError::UnboundRow) }
            slots[at] = Some((row, stamp));
            taken += 1;
            Ok(())
        };
        if rebuild {
            for (row, v) in &kept {
                let h = heap.with_live_wide(v, |w| mix(limbs_mixed(w.0, Cell::get), v.header.0))?;
                if *row != (h & (!0_u64 << PLACE) | v.value.payload() as u64) {
                    return Err(SpanError::UnboundRow);
                }
                insert(*row, RowStamp::Live(v.clone()))?;
            }
        }
        for (row, stamp) in dense { insert(row, stamp)?; }

        self.near.cells.with_range(0..LOW_NEAR_SLOTS, |near| {
            self.far.cells.with_range(0..FAR_SLOTS, |far| {
                // Both actual native ranges are validated before any store.
                for (cell, entry) in far.iter().zip(&slots) {
                    cell.set(entry.as_ref().map_or(0, |r| r.0));
                }
                for cell in near { cell.set(0); }
            })
        })??;
        for (stamp, dest) in self.far.stamps.iter_mut().zip(slots) {
            *stamp = dest.map(|entry| entry.1);
        }
        self.near.stamps.fill(None);
        self.near.taken = 0;
        self.far.taken = taken;
        self.born = id.0.end;
        if rebuild {
            self.held = kept.len();
            self.met = 0;
            self.kept = kept;
            self.deferred = None;
        }
        Ok(tail)
    }
}

struct FarRestPlan {
    tail: [Range<usize>;2],
    prefix_clear: [usize;2],
    resulting_most: u32,
}

impl LowUseFar {
    // Only the measured far-table component; does not clear near/heap, the
    // kept-policy fields, hot, or the Hand. An entire original rest needs
    // reviewed ownership of all of those at the same logical boundary.
    fn rest_far_readable<R>(
        &mut self, heap: &WideHeap, ledger: &HeapReadiness, probes: [usize;3],
        observe: impl for<'r> FnOnce(FarRestPlan,&'r [Cell<u64>],[OldRestCell<'r>;3])->R,
    ) -> Result<R,SpanError> {
        heap.check_attempt_live()?;
        if heap.pending.is_some() { return Err(SpanError::PendingRow) }
        if (self.far.bits,self.far.most,self.far.taken)!=(17,17,40960)
            || self.far.stamps.len()!=1<<17 || probes.iter().any(|&p|p>=1<<17)
        { return Err(SpanError::TableLifecycle) }
        let caps = ledger.rest_plan(heap.top)?.row_caps;
        let most_mid = self.far.most.min(caps[0]);
        let most_out = most_mid.min(caps[1]);
        let first=10;
        let plan=FarRestPlan{
            tail: [1 << most_mid..1 << self.far.most, 1 << most_out..1 << most_mid],
            prefix_clear: [1 << first,0],
            resulting_most: most_out.max(first),
        };
        let far=&mut self.far;
        let (bits, most, taken, stamps) = (&mut far.bits,&mut far.most,&mut far.taken,&mut far.stamps);
        far.cells.with_range(0..1 << 17,|raw| {
            let old = probes.map(|i| OldRestCell { address_before: std::ptr::from_ref(&raw[i]).addr(),
                value_before: raw[i].get(), cell: &raw[i] });
            for phase in 0..2 {
                // Exact measured original order: tail release, most bound;
                // then active prefix clear unless already FIRST/empty.
                for cell in &raw[plan.tail[phase].clone()] { cell.set(0); }
                *most = if phase==0 { most_mid } else { most_out };
                let clear=plan.prefix_clear[phase];
                if clear != 0 {
                    for cell in &raw[..clear] { cell.set(0); }
                    stamps.truncate(clear);
                    stamps.fill(None);
                }
                *bits = first;
                *taken = 0;
                *most = (*most).max(first);
            }
            observe(plan,raw,old)
        })
    }
}

// Storage-only binding for genuine original code bytes. No PC dispatch,
// executable use, trusted Lowered state or production frame is accepted.
struct NativeCodeArena {
    cells: Arena,
    cursor: usize,
    charged: usize,
    heap_end: usize,
    generation: Rc<()>,
    observed_target: Option<usize>,
}
struct CodeTarget {
    generation: Weak<()>,
    slot: usize,
}
impl NativeCodeArena {
    fn load_observed(
        capacity: usize, words: &[u64], charged: usize, heap_end: usize, target: usize,
    ) -> Result<Self,SpanError> {
        use crate::code::FIXED;
        if words.len() <= RESET_USUAL/8 || words.len()>capacity || target >= words.len()
            || words[..FIXED.len()] != FIXED || charged==0
        { return Err(SpanError::TableLifecycle) }
        let code=(words[target]>>32) as usize;
        if code < FIXED.len() || code >= words.len() { return Err(SpanError::UnboundRow) }
        let mut cells=Arena::reserve(capacity)?;
        cells.native_commit_through(words.len())?;
        cells.with_range(0..words.len(), |raw| raw.iter().zip(words).for_each(|(c,w)|c.set(*w)))?;
        Ok(Self { cells, cursor: words.len(), charged, heap_end, generation: Rc::new(()),
            observed_target: Some(target) })
    }

    fn observation_token(&self) -> Result<CodeTarget,SpanError> {
        Ok(CodeTarget { slot: self.observed_target.ok_or(SpanError::UnboundRow)?,
            generation: Rc::downgrade(&self.generation) })
    }

    fn read_observed_target(&self, token: &CodeTarget) -> Result<u64,SpanError> {
        let active_generation=token.generation.upgrade().ok_or(SpanError::Retired)?;
        if !Rc::ptr_eq(&active_generation,&self.generation) { return Err(SpanError::Retired) }
        if self.observed_target != Some(token.slot) || token.slot>=self.cursor {
            return Err(SpanError::UnboundRow);
        }
        self.cells.with_range(token.slot..token.slot+1,|raw| raw[0].get())
    }

    fn rest_code_readable<R>(&mut self, heap: &WideHeap, probes: [usize;3],
        observe: impl for<'r>FnOnce([[u64;5];4], &'r [Cell<u64>], [OldRestCell<'r>;3])->R,
    ) -> Result<R,SpanError> {
        use crate::code::FIXED;
        heap.check_attempt_live()?;
        if heap.pending.is_some() { return Err(SpanError::PendingRow) }
        // Only the measured inactive evaluator/cursor shape; the owner has no
        // entry into a native Session and no actual executing code handles.
        let initial=self.cursor;
        if initial<=RESET_USUAL/8 || self.observed_target.is_none()
            || probes.iter().any(|&i| i>=initial) { return Err(SpanError::TableLifecycle) }
        let repaid=self.heap_end.checked_add(self.charged).ok_or(SpanError::Overflow)?;
        if repaid>heap.arena.capacity_cells() { return Err(SpanError::Bound) }
        let new_generation=Rc::new(());
        let (cursor,charged,heap_end,active_generation,entry)=( &mut self.cursor,&mut self.charged,
            &mut self.heap_end,&mut self.generation,&mut self.observed_target);
        self.cells.with_range(0..initial,|raw| {
            let old=probes.map(|i|OldRestCell { address_before:std::ptr::from_ref(&raw[i]).addr(),
                value_before:raw[i].get(), cell:&raw[i] });
            let mut phases=[[0;5];4];
            *active_generation=new_generation;
            for phase in 0..2 {
                phases[2*phase]=[0,*cursor as u64,*charged as u64,*heap_end as u64,u64::from(entry.is_none())];
                for cell in &raw[(RESET_USUAL/8).min(*cursor)..*cursor] { cell.set(0); }
                *entry=None;
                *heap_end+=std::mem::take(charged);
                *cursor=0;
                for (cell,value) in raw[..FIXED.len()].iter().zip(FIXED) { cell.set(value); }
                *cursor=FIXED.len();
                phases[2*phase+1]=[1,*cursor as u64,*charged as u64,*heap_end as u64,u64::from(entry.is_none())];
            }
            observe(phases,raw,old)
        })
    }
}
