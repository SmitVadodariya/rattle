// SPDX-License-Identifier: Apache-2.0
//! Experimental monotonic local Judge arena for Win64.
//! This is not wired to Machine: existing Room assumes every potential window
//! is already accessible. This owner grants only individually validated borrows.

use crate::heap_placement::{
    finish_fresh_metadata, limbs_mixed, matching_parts, matching_row_hint, mix, used_limb_count,
    wide_limb_start,
};
use crate::heap_tables::{Tier, find_in_table, grown_table_bits, rehash_vacancy, route_tables};
use crate::room_bounds::{cell_range, extent_end};
use crate::value::{Header, Kind, PLACE, Tag, Val};
use std::cell::Cell;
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
    index: BTreeMap<u64, Vec<IndexedWide>>,
}
impl WideHeap {
    pub(crate) fn reserve(capacity: usize) -> Result<Self, SpanError> {
        Ok(Self { arena: Arena::reserve(capacity)?, owner: Rc::new(()), generation: Rc::new(()), top: 0, index: BTreeMap::new() })
    }

    fn publish_fresh_big(&mut self, limbs: &[u64]) -> Result<LiveWide, SpanError> {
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

        self.arena.native_commit_through(end)?;
        // Slots are checked together before any writes; no pending capability is
        // produced on arithmetic, allocation, or native-readiness failure.
        self.arena.with_range(start..end, |cells| {
            cells[at-start..].iter().zip(limbs.iter()).for_each(|(cell, word)| cell.set(*word));
            finish_fresh_metadata(start, at, header.0, |index, word| cells[index-start].set(word));
        })?;
        self.top = end;
        Ok(LiveWide {
            identity: Rc::new(()),
            owner: Rc::downgrade(&self.owner),
            generation: Rc::downgrade(&self.generation),
            start, end, value, header,
        })
    }

    fn require_current(&self, live: &LiveWide) -> Result<(), SpanError> {
        let owner = live.owner.upgrade().ok_or(SpanError::Retired)?;
        if !Rc::ptr_eq(&owner, &self.owner) {
            return Err(SpanError::WrongOwner);
        }
        let generation = live.generation.upgrade().ok_or(SpanError::Retired)?;
        if !Rc::ptr_eq(&generation, &self.generation) {
            return Err(SpanError::Retired);
        }
        if live.end > self.top { return Err(SpanError::Publication) }
        Ok(())
    }

    pub(crate) fn with_live_wide<T>(
        &self, live: &LiveWide, f: impl for<'a> FnOnce(WideLimbs<'a>) -> T,
    ) -> Result<T, SpanError> {
        self.require_current(live)?;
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
        let live = self.publish_fresh_big(normalized)?;
        let row = hash & hash_mask | live.value.payload() as u64;
        self.index.entry(key).or_default().push(IndexedWide { row, live: live.clone() });
        Ok(InternedWide::Fresh(live))
    }

    /// Logical bulk retirement (not OS decommit). All old handles are revoked
    /// before positions can be reused, including when the address stays equal.
    /// The exclusive borrow forbids an outstanding scoped native read.
    pub(crate) fn retire_generation(&mut self) {
        self.generation = Rc::new(());
        self.index.clear();
        self.top = 0;
    }
}

/// A measured Machine-shaped native row table. Numeric offsets are not
/// ownership. Every nonzero row has a same-slot capability stamp.
struct RoutedRows {
    cells: Arena,
    stamps: Vec<Option<LiveWide>>,
    bits: u32,
    taken: usize,
}
impl RoutedRows {
    fn with_first_bits(bits: u32) -> Result<Self, SpanError> {
        if !(10..=16).contains(&bits) { return Err(SpanError::TableLifecycle) }
        let rows = 1usize << bits;
        let mut cells = Arena::reserve(rows)?;
        cells.native_commit_through(rows)?;
        Ok(Self { cells, stamps: vec![None; rows], bits, taken: 0 })
    }

    fn read(&self, slot: usize) -> Result<u64, SpanError> {
        self.cells.with_range(slot..slot+1, |p| p[0].get())
    }

    fn puts_stamp(&mut self, slot: usize, hash: u64, live: &LiveWide) -> Result<(), SpanError> {
        // The original cannot continue past its configured table geometry.
        // Full-window resize/clear remains unported in this native adapter.
        if slot >= self.stamps.len() || self.taken + 1 >= 1 << (self.bits - 1) {
            return Err(SpanError::TableLifecycle);
        }
        if self.read(slot)? != 0 || self.stamps[slot].is_some() {
            return Err(SpanError::UnboundRow);
        }
        let row = hash & (!0_u64 << PLACE) | live.value.payload() as u64;
        self.cells.with_range(slot..slot+1, |p| p[0].set(row))?;
        self.stamps[slot] = Some(live.clone());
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
                let live = self.stamps[i].as_ref().ok_or(SpanError::UnboundRow)?;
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
        find_in_table(
            self.bits, h, |slot| self.read(slot),
            |slot, row| {
                let live = self.stamps[slot].as_ref().ok_or(SpanError::UnboundRow)?;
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

    pub(crate) fn index_live(
        &mut self, heap: &WideHeap, tier: Tier, live: &LiveWide,
    ) -> Result<usize, SpanError> {
        let h = heap.with_live_wide(live, |w| mix(limbs_mixed(w.0, Cell::get), live.header.0))?;
        let parts = heap.with_live_wide(live, |w| w.0.iter().map(Cell::get).collect::<Vec<_>>())?;
        let table = self.rows_mut(tier);
        match table.find(heap, h, live.header, &parts)? {
            Ok(known) => {
                table.stamps.iter().position(|entry| {
                    entry.as_ref().is_some_and(|v| Rc::ptr_eq(&v.identity,&known.identity))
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
