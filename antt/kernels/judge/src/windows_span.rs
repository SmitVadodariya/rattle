// SPDX-License-Identifier: Apache-2.0
//! Experimental monotonic local Judge arena for Win64.
//! This is not wired to Machine: existing Room assumes every potential window
//! is already accessible. This owner grants only individually validated borrows.

use crate::heap_placement::{finish_fresh_metadata, used_limb_count, wide_limb_start};
use crate::room_bounds::{cell_range, extent_end};
use crate::value::{Header, Kind, Tag, Val};
use std::cell::Cell;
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
pub(crate) struct LiveWide {
    owner: Weak<()>,
    generation: Weak<()>,
    start: usize,
    end: usize,
    value: Val,
    header: Header,
}

/// A small canonical-Big-only native heap. The real Windows Judge does not
/// create this store yet. There is no deduplication or general term interning.
pub(crate) struct WideHeap {
    arena: Arena,
    owner: Rc<()>,
    generation: Rc<()>,
    top: usize,
}
impl WideHeap {
    pub(crate) fn reserve(capacity: usize) -> Result<Self, SpanError> {
        Ok(Self { arena: Arena::reserve(capacity)?, owner: Rc::new(()), generation: Rc::new(()), top: 0 })
    }

    pub(crate) fn publish_big(&mut self, limbs: &[u64]) -> Result<LiveWide, SpanError> {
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
            owner: Rc::downgrade(&self.owner),
            generation: Rc::downgrade(&self.generation),
            start, end, value, header,
        })
    }

    pub(crate) fn with_live_wide<T>(
        &self, live: &LiveWide, f: impl for<'a> FnOnce(WideLimbs<'a>) -> T,
    ) -> Result<T, SpanError> {
        let owner = live.owner.upgrade().ok_or(SpanError::Retired)?;
        if !Rc::ptr_eq(&owner, &self.owner) {
            return Err(SpanError::WrongOwner);
        }
        let generation = live.generation.upgrade().ok_or(SpanError::Retired)?;
        if !Rc::ptr_eq(&generation, &self.generation) {
            return Err(SpanError::Retired);
        }
        if live.end > self.top { return Err(SpanError::Publication) }
        self.arena.with_checked_big(live.value,live.header,live.start..live.end,|_, cells| f(WideLimbs(cells)))
    }

    /// Logical bulk retirement (not OS decommit). All old handles are revoked
    /// before positions can be reused, including when the address stays equal.
    /// The exclusive borrow forbids an outstanding scoped native read.
    pub(crate) fn retire_generation(&mut self) {
        self.generation = Rc::new(());
        self.top = 0;
    }
}
