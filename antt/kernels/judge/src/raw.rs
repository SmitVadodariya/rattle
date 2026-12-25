// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! The file with the `unsafe` code, four calls of which term.rs answers for: memory that is reserved whole and committed as it is touched.

use crate::globals::Globals;
#[cfg(not(target_os = "windows"))]
use crate::limit::stack_address;
use crate::limit::{Limit, Meter, limit};
use crate::machine::{Machine, Memory};
use crate::room_bounds::{CellBounds, cell_range};
use std::cell::Cell;
use std::marker::PhantomData;
use std::ops::Range;
#[cfg(target_os = "windows")]
use std::sync::atomic::Ordering::Acquire;
use std::sync::atomic::Ordering::{Relaxed, Release};
use std::sync::atomic::{AtomicU32, AtomicU64, AtomicUsize};
use std::sync::{Arc, Mutex};

#[cfg(test)]
mod tests;

#[cfg(target_os = "windows")]
pub(crate) struct WindowsMemorySample {
    pub(crate) private_commit: usize,
    pub(crate) reported_commit_limit: u64,
    pub(crate) available_commit_hint: u64,
    pub(crate) immediate_job_at_observation: Option<crate::windows_budget::ImmediateJob>,
}
#[cfg(target_os = "windows")]
pub(crate) fn windows_system_geometry() -> crate::windows_budget::SystemGeometry {
    win32::system_geometry()
}
#[cfg(target_os = "windows")]
pub(crate) fn windows_memory_observation()
-> Result<WindowsMemorySample, crate::windows_budget::DiscoverError> {
    win32::memory_observation()
}
#[cfg(all(test, target_os = "windows"))]
pub(crate) use win32::fixture_job;
#[cfg(all(test, target_os = "windows"))]
pub(crate) use win32::{backed_bytes as fixture_backed_bytes, ballast as fixture_ballast};

/// Miri has not these three: what the system may do is done here.
#[cfg(miri)]
mod libc {
    pub use ::libc::*;

    pub const MAP_NORESERVE: c_int = 0;

    pub unsafe fn getrlimit(_: __rlimit_resource_t, limit: *mut rlimit) -> c_int {
        // SAFETY: the caller's.
        unsafe { (*limit).rlim_cur = RLIM_INFINITY };
        0
    }

    /// Of pages that are free to be taken, every other one is.
    pub unsafe fn madvise(at: *mut c_void, len: usize, how: c_int) -> c_int {
        let (page, step) = (super::page(), if how == MADV_FREE { 2 } else { 1 });
        for k in (0..len / page)
            .step_by(step)
            .filter(|_| how != MADV_POPULATE_WRITE)
        {
            // SAFETY: the caller's.
            unsafe { at.byte_add(k * page).write_bytes(0, page) };
        }
        0
    }
}

/// The bytes that the process may map, or those that it may write if they are fewer.
#[cfg(not(target_os = "windows"))]
pub fn address_space() -> usize {
    let [all, written] = [libc::RLIMIT_AS, libc::RLIMIT_DATA].map(|resource| {
        let mut limit = libc::rlimit {
            rlim_cur: 0,
            rlim_max: 0,
        };
        // SAFETY: it writes to `limit` alone.
        unsafe { libc::getrlimit(resource, &mut limit) };
        limit.rlim_cur as usize
    });
    all.min(written)
}

// This geometry policy is not a statement of the process's available
// commit or the effective limits of its native Job ancestors.
#[cfg(target_os = "windows")]
pub fn address_space() -> usize {
    win32::BACKING_CEILING
}

#[cfg(target_os = "windows")]
pub(crate) fn windows_managed_available() -> usize {
    win32::available()
}

/// Whether the process may map less than 64 TiB.
pub fn is_short() -> bool {
    (address_space() as u64) < 1 << 46
}

/// One of 2,048 addresses that lie 32 GiB apart. None at 32 bits.
#[cfg(not(target_os = "windows"))]
fn roomy(k: usize) -> Option<usize> {
    usize::try_from((1u64 << 45) + ((k as u64 % 2048) << 35)).ok()
}

/// What Linux alone offers: a mapping at one address or none, pages that read as zero once they are given back, and
/// pages asked for ahead.
#[cfg(all(target_os = "linux", not(antt_any_unix)))]
mod os {
    pub const THERE: i32 = libc::MAP_FIXED_NOREPLACE;
    pub const ZEROED: Option<i32> = Some(libc::MADV_DONTNEED);
    pub const AHEAD: Option<i32> = Some(libc::MADV_POPULATE_WRITE);
}

#[cfg(all(
    not(target_os = "windows"),
    not(all(target_os = "linux", not(antt_any_unix)))
))]
mod os {
    pub const THERE: i32 = 0;
    pub const ZEROED: Option<i32> = None;
    pub const AHEAD: Option<i32> = None;
}

/// Zeroed address space for `len` values of `T`, if there is so much.
fn reserve<T>(len: usize) -> Option<*mut T> {
    map(0, len.checked_mul(size_of::<T>())?).map(<*mut u8>::cast)
}

/// The same in bytes, at the address `at` and nowhere else, unless that is 0.
#[cfg(not(target_os = "windows"))]
fn map(at: usize, bytes: usize) -> Option<*mut u8> {
    let there = if at == 0 { 0 } else { os::THERE };
    let flags = libc::MAP_PRIVATE | libc::MAP_ANON | libc::MAP_NORESERVE | there;
    let hint = std::ptr::without_provenance_mut(at);
    // SAFETY: a fresh anonymous mapping aliases nothing, and this one replaces none.
    let p = unsafe {
        libc::mmap(
            hint,
            bytes,
            libc::PROT_READ | libc::PROT_WRITE,
            flags,
            -1,
            0,
        )
    };
    if p != libc::MAP_FAILED && at != 0 && p != hint {
        // SAFETY: it was made just now, by a system that took the address for a hint.
        unsafe { libc::munmap(p, bytes) };
        return None;
    }
    (p != libc::MAP_FAILED).then_some(p.cast())
}

#[cfg(target_os = "windows")]
fn map(at: usize, bytes: usize) -> Option<*mut u8> {
    // An existing allocation is never extended by making an unrelated
    // reservation. Bounded Words start fully backed on this platform.
    if at != 0 {
        return None;
    }
    win32::map(bytes)
}

#[cfg(not(target_os = "windows"))]
fn page() -> usize {
    // SAFETY: it reads a number.
    unsafe { libc::sysconf(libc::_SC_PAGESIZE) as usize }
}
#[cfg(target_os = "windows")]
fn page() -> usize {
    win32::page()
}

/// Release one complete mapping only after its original owner/borrows end.
unsafe fn unmap<T>(base: *mut T, bytes: usize) {
    #[cfg(not(target_os = "windows"))]
    // SAFETY: same exact owned mapping and caller preconditions as munmap.
    unsafe {
        libc::munmap(base.cast(), bytes);
    }
    #[cfg(target_os = "windows")]
    // SAFETY: same exact owned mapping, original base and no held aliases.
    unsafe {
        win32::unmap(base.cast(), bytes);
    }
}

/// What threads write, on cache lines of its own.
#[derive(Default)]
#[repr(align(128))]
pub struct Apart<T>(pub T);

/// An array of `u32` that threads extend, each through a [`Chunk`] of its own. A word is written before anyone else
/// learns its place, and not again unless no one else has; but for [`Words::cell`]s, which are atomic from then on.
pub struct Words {
    base: *mut u32,
    #[cfg(target_os = "windows")]
    native_pages: Option<win32::WordPages>,
    /// A power of two, less one. So many words are mapped, as many again, or `LONGEST` if that is less, and 2¹⁴ more.
    mask: AtomicUsize,
    /// to how many it may grow
    most: usize,
    /// low places lie below this
    low: usize,
    /// the first place that no chunk holds, in the low part and above
    next: Apart<[AtomicUsize; 2]>,
    /// the words that were asked for in the low part
    asked: AtomicUsize,
    growing: Mutex<()>,
}

// SAFETY: chunks are disjoint, a place is handed to others only after its run was written, and cells are atomic.
unsafe impl Sync for Words {}
// SAFETY: it owns its mapping.
unsafe impl Send for Words {}

/// A part of [`Words`] that one thread may write.
#[derive(Default)]
pub struct Chunk {
    /// what was written from here on may be taken back
    mark: usize,
    next: usize,
    end: usize,
}

impl Chunk {
    pub fn room(&self) -> usize {
        self.end - self.next
    }

    pub fn mark(&mut self) {
        self.mark = self.next;
    }

    pub fn take_back(&mut self) {
        self.next = self.mark;
    }

    pub fn since_mark(&self, at: usize) -> bool {
        (self.mark..self.next).contains(&at)
    }
}

/// The longest run.
pub const LONGEST: usize = 1 << 23;
const CHUNK: usize = 1 << 16;
const FEW: usize = 1 << 19;

/// The bytes that are mapped for so many words.
fn mapped(len: usize) -> usize {
    4 * (len + len.min(LONGEST) + (1 << 14))
}

/// A place in [`Words`]. Its readers take `k` modulo 16, so they go at most 15 words past what `get` reaches.
#[derive(Clone, Copy)]
pub struct Near<'a>(*const u32, usize, PhantomData<&'a Words>);

impl<'a> Near<'a> {
    #[inline(always)]
    pub fn word(self, k: usize) -> u32 {
        // SAFETY: `mapped` maps 2¹⁴ words past all that `get` reaches, and the writers' callers see to it that it is not being written.
        unsafe { self.0.add(k % 16).read() }
    }

    #[inline(always)]
    pub fn fetch(self) {
        fetch(self.0);
    }

    /// The `len` words from the k-th on.
    #[inline(always)]
    pub fn run(self, k: usize, len: usize) -> &'a [u32] {
        // SAFETY: the same.
        unsafe { std::slice::from_raw_parts(self.0.add(k % 16), (len % LONGEST) & self.1) }
    }
}

impl Words {
    /// At most `most` words, a power of two. Unless address space is free, they begin as a few, at an address with
    /// much room behind it, and more are mapped there on need.
    #[cfg(any(not(target_os = "windows"), test))]
    pub fn new(most: usize) -> Words {
        Words::begin(most, is_short() && most > FEW)
    }

    #[cfg(any(not(target_os = "windows"), test))]
    fn begin(most: usize, short: bool) -> Words {
        #[cfg(not(target_os = "windows"))]
        let (len, most, base) = {
            let first = (stack_address() >> 20) * 61;
            let few = |k: usize| Some((FEW, most, map(roomy(first + k)?, mapped(FEW))?));
            let fits = |k: u32| Some((most >> k, most >> k, map(0, mapped(most >> k))?));
            (short.then(|| (0..2048).find_map(few)).flatten())
                .or_else(|| (2 * u32::from(short)..most.ilog2()).find_map(fits))
                .unwrap_or_else(|| limit(Limit::Memory))
        };
        #[cfg(target_os = "windows")]
        let (len, most, base) = {
            let _ = short;
            // Do not shrink a requested Words arena or claim adjacent room
            // if it isn't backed. The bounded Windows profile is whole-owned.
            (
                most,
                most,
                map(0, mapped(most)).unwrap_or_else(|| limit(Limit::Memory)),
            )
        };
        #[cfg(target_os = "windows")]
        {
            Self::from_initial(len, most, base, None)
        }
        #[cfg(not(target_os = "windows"))]
        {
            Self::from_initial(len, most, base)
        }
    }

    #[cfg(target_os = "windows")]
    pub(crate) fn new_growing_native(most: usize) -> Words {
        let len = most.min(FEW);
        let owned = win32::WordPages::new(mapped(len), mapped(most))
            .unwrap_or_else(|| limit(Limit::Memory));
        Self::from_initial(len, most, owned.base(), Some(owned))
    }

    fn from_initial(
        len: usize,
        most: usize,
        base: *mut u8,
        #[cfg(target_os = "windows")] native_pages: Option<win32::WordPages>,
    ) -> Words {
        let low = (len / 4).min(1 << 23);
        Words {
            base: base.cast(),
            #[cfg(target_os = "windows")]
            native_pages,
            mask: AtomicUsize::new(len - 1),
            most,
            low,
            next: Apart([AtomicUsize::new(low), AtomicUsize::new(8)]),
            asked: AtomicUsize::new(0),
            growing: Mutex::default(),
        }
    }

    /// Whether the places below `end` are there.
    fn reach(&self, end: usize) -> bool {
        let _alone = self.growing.lock();
        let (len, wider) = (self.mask.load(Relaxed) + 1, end.next_power_of_two());
        if len < wider {
            if wider > self.most {
                return false;
            }
            #[cfg(target_os = "windows")]
            let grew = self
                .native_pages
                .as_ref()
                .is_some_and(|owned| owned.grow(mapped(len), mapped(wider)));
            #[cfg(not(target_os = "windows"))]
            let grew = map(self.base.addr() + mapped(len), mapped(wider) - mapped(len)).is_some();
            // The exclusive growth lock publishes only verified additional
            // pages. Old readers retain their previous fully readable span.
            if !grew {
                return false;
            }
            self.mask.store(wider - 1, Release);
        }
        true
    }

    /// No place has been given from here on.
    #[cfg(test)]
    pub fn top(&self) -> usize {
        self.next.0[0].load(Relaxed)
    }

    /// All places are given that 31 bits can name.
    pub fn ended(&self) -> bool {
        self.next.0[0].load(Relaxed) >= 1 << 31
    }

    pub fn low_taken(&self) -> usize {
        self.asked.load(Relaxed)
    }

    /// Room for `need` words or more; `low`: beside the other lists, while there is room.
    pub fn chunk(&self, low: bool, need: usize) -> Option<Chunk> {
        let size = need.max(if low { 1 << 10 } else { CHUNK });
        let low = low && self.asked.fetch_add(size, Relaxed) + size < self.low / 2;
        // (a request that is refused moves `next` too, which must not wrap at 32 bits)
        if self.next.0[usize::from(low)].load(Relaxed) > self.most {
            return None;
        }
        let next = self.next.0[usize::from(low)].fetch_add(size, Relaxed);
        let end = next + size;
        let there = if low {
            end <= self.low
        } else {
            self.reach(end)
        };
        there.then_some(Chunk {
            mark: next,
            next,
            end,
        })
    }

    /// Gives back the pages of a chunk's free part.
    ///
    /// # Safety
    /// No one reads that part, or holds a borrow of it.
    pub unsafe fn recycle(&self, chunk: &mut Chunk) {
        let at = |place: usize| self.base.addr() + 4 * place;
        give_back(self.base, pages(at(chunk.next), at(chunk.end)));
    }

    /// Writes `head` and `tail`, and gives the place of `head`.
    ///
    /// # Safety
    /// No one reads the chunk's free part, or holds a borrow of it.
    #[inline]
    pub unsafe fn push<const N: usize>(&self, c: &mut Chunk, head: &[u32; N], tail: &[u32]) -> u32 {
        let at = c.next;
        assert!(N + tail.len() <= c.room() && c.end <= self.mask() + 1);
        c.next = at + N + tail.len();
        // SAFETY: at..c.next lies in that part, which is mapped.
        unsafe {
            self.base.add(at).cast::<[u32; N]>().write(*head);
            (tail.iter().zip(at + N..)).for_each(|(&word, k)| self.base.add(k).write(word));
        }
        at as u32
    }

    /// Writes a word again.
    ///
    /// # Safety
    /// No one reads it meanwhile, or holds a borrow of it.
    pub unsafe fn mend(&self, c: &mut Chunk, at: usize, word: u32) {
        assert!(c.since_mark(at));
        // SAFETY: it is mapped, and the rest is the caller's.
        unsafe { self.base.add(at & self.mask()).write(word) }
    }

    /// # Safety
    /// While the borrow lasts, and once others know its place, the word is used in this way alone.
    #[inline(always)]
    pub unsafe fn cell(&self, at: usize) -> &AtomicU32 {
        // SAFETY: it is mapped and aligned, and the rest is the caller's.
        unsafe { AtomicU32::from_ptr(self.base.add(at & self.mask())) }
    }

    #[inline(always)]
    fn mask(&self) -> usize {
        #[cfg(target_os = "windows")]
        {
            self.mask.load(Acquire)
        }
        #[cfg(not(target_os = "windows"))]
        {
            self.mask.load(Relaxed)
        }
    }

    /// The `len` words from place `at` on.
    #[inline(always)]
    pub fn get(&self, at: usize, len: usize) -> &[u32] {
        let mask = self.mask();
        // SAFETY: every such range is mapped, and the writers' callers see to it that it is not written meanwhile.
        unsafe { std::slice::from_raw_parts(self.base.add(at & mask), (len % LONGEST) & mask) }
    }

    #[inline(always)]
    pub fn near(&self, at: usize) -> Near<'_> {
        let mask = self.mask();
        Near(self.base.wrapping_add(at & mask), mask, PhantomData)
    }

    #[inline(always)]
    pub fn word(&self, at: usize) -> u32 {
        // SAFETY: as above.
        unsafe { self.base.add(at & self.mask()).read() }
    }
}

/// For the tests, in which Miri judges each call.
#[cfg(test)]
impl Words {
    fn pushed<const N: usize>(&self, c: &mut Chunk, head: &[u32; N], tail: &[u32]) -> u32 {
        // SAFETY: the test's.
        unsafe { self.push(c, head, tail) }
    }

    fn mended(&self, c: &mut Chunk, at: usize, word: u32) {
        // SAFETY: the same.
        unsafe { self.mend(c, at, word) }
    }

    fn recycled(&self, c: &mut Chunk) {
        // SAFETY: the same.
        unsafe { self.recycle(c) }
    }

    fn link(&self, at: usize) -> &AtomicU32 {
        // SAFETY: the same.
        unsafe { self.cell(at) }
    }
}

impl Drop for Words {
    fn drop(&mut self) {
        #[cfg(target_os = "windows")]
        if self.native_pages.is_some() {
            // WordPages owns the single reservation and its entire charge.
            // Its field drop runs only after all Words borrows have ended.
            return;
        }
        // SAFETY: the mapping is this value's own, and no borrow of it is left.
        unsafe { unmap(self.base, mapped(self.mask() + 1)) };
    }
}

/// So many words of a room, and of what is mapped past its end, that no `u16` lies outside.
pub type Window = [Cell<u64>; 1 << 16];

/// Words for one thread at a time, zero at first; a power of two of them.
pub struct Cells(*mut Cell<u64>, usize, usize);

// SAFETY: it owns its mapping, and a `Room` cannot leave the thread that borrows it.
unsafe impl Send for Cells {}

/// A borrow of them, in which a place is cut to their number.
#[derive(Clone, Copy)]
pub struct Room<'h> {
    base: *const Cell<u64>,
    /// their number, less one
    mask: usize,
    /// Number of cells in the actual mapping, including any window padding.
    mapped: usize,
    of: PhantomData<&'h Cell<u64>>,
}

impl Cells {
    /// None: the address space is not to be had.
    pub fn new(len: usize) -> Option<Cells> {
        Self::with_padding(len, size_of::<Window>() / 8)
    }

    /// A scalar/range-only room has no need to map a whole window past its end.
    pub fn new_exact(len: usize) -> Option<Cells> {
        Self::with_padding(len, 0)
    }

    fn with_padding(len: usize, padding: usize) -> Option<Cells> {
        assert!(len.is_power_of_two());
        reserve(len.checked_add(padding)?).map(|base| Cells(base, len, padding))
    }

    pub fn room(&self) -> Room<'_> {
        Room {
            base: self.0,
            mask: self.1 - 1,
            mapped: self.1 + self.2,
            of: PhantomData,
        }
    }
}

impl<'h> Room<'h> {
    /// Logical capacity in cells. Reading this scalar does not create a memory borrow.
    #[inline(always)]
    pub(crate) fn len(self) -> usize {
        self.mask + 1
    }

    #[inline(always)]
    pub fn at(self, place: usize) -> &'h Cell<u64> {
        // SAFETY: the masked index is inside the logical room, hence mapped.
        // A scalar access does not create a borrow of the following window.
        unsafe { &*self.base.add(place & self.mask) }
    }

    #[inline(always)]
    pub fn all(self) -> &'h [Cell<u64>] {
        // SAFETY: the mapping lives as long as the borrow, and all zeros is a value.
        unsafe { std::slice::from_raw_parts(self.base, self.len()) }
    }

    /// Borrow only this logical interval, without first constructing the complete slice.
    #[inline(always)]
    #[track_caller]
    pub(crate) fn range(self, wanted: Range<usize>) -> &'h [Cell<u64>] {
        let (from, to) = (wanted.start, wanted.end);
        let wanted = match cell_range(self.len(), wanted) {
            Ok(range) => range,
            Err(CellBounds::Reversed) => panic!("slice index starts at {from} but ends at {to}"),
            Err(CellBounds::End) => panic!(
                "range end index {to} out of range for slice of length {}",
                self.len()
            ),
        };
        // SAFETY: current Room backing is entirely mapped and readable/writable for
        // its lifetime. The scalar check proves offset and length lie in that mapping.
        // This method alone is not a Windows readiness check.
        unsafe { std::slice::from_raw_parts(self.base.add(wanted.start), wanted.len()) }
    }

    #[inline(always)]
    fn window(self, place: usize) -> &'h Window {
        let at = place & self.mask;
        assert!(
            size_of::<Window>() / 8 <= self.mapped - at,
            "window exceeds mapped room"
        );
        // SAFETY: the checked complete window is mapped for this same-thread borrow.
        unsafe { &*self.base.add(at).cast() }
    }

    /// From a place that needs no cutting, unless the caller is wrong.
    #[inline(always)]
    pub fn from(self, place: usize) -> &'h Window {
        assert!(place <= self.mask);
        self.window(place)
    }

    /// Where the window begins.
    #[inline(always)]
    pub fn place(self, it: &Window) -> usize {
        it.as_ptr().addr().wrapping_sub(self.base.addr()) / 8
    }
}

/// The whole pages between two addresses.
fn pages(from: usize, to: usize) -> Range<usize> {
    let page = page();
    from.next_multiple_of(page).min(to)..(to / page * page).max(from.next_multiple_of(page).min(to))
}

/// Whether they were given back, of the memory to which `among` points. On Linux they then read as zero; elsewhere
/// only if they were zero before.
#[cfg(not(target_os = "windows"))]
fn give_back<T>(among: *const T, pages: Range<usize>) -> bool {
    let (from, how) = (
        among.with_addr(pages.start).cast_mut().cast(),
        os::ZEROED.unwrap_or(libc::MADV_FREE),
    );
    // SAFETY: each caller names memory that it alone holds and may set to zero.
    pages.is_empty() || unsafe { libc::madvise(from, pages.len(), how) } == 0
}

#[cfg(target_os = "windows")]
fn give_back<T>(_: *const T, _: Range<usize>) -> bool {
    // No decommit on this path. Unpublished draft space remains owned and
    // backed until whole-owner retirement.
    false
}

/// Asks for the pages at once, which are about to be written. (An older system refuses, and nothing is lost.)
#[cfg(not(target_os = "windows"))]
pub fn commit(words: &[Cell<u64>]) {
    let all = words.as_ptr_range();
    let whole = pages(all.start.addr(), all.end.addr());
    let from = all.start.with_addr(whole.start).cast_mut().cast();
    if let Some(how) = os::AHEAD {
        // SAFETY: it changes no content.
        unsafe { libc::madvise(from, whole.len(), how) };
    }
}

#[cfg(target_os = "windows")]
pub fn commit(_: &[Cell<u64>]) {
    // The bounded allocation admitted only fully backed readable/writable
    // memory. This original API is advice, not a new allocation authority.
}

/// Sets the words to zero, and gives their whole pages back.
#[cfg(not(target_os = "windows"))]
pub fn release(words: &[Cell<u64>]) {
    let all = words.as_ptr_range();
    let whole = pages(all.start.addr(), all.end.addr());
    let [from, to] = [whole.start, whole.end].map(|at| (at - all.start.addr()) / 8);
    if os::ZEROED.is_none() {
        words[from..to].iter().for_each(|w| w.set(0));
    }
    let gone = if give_back(all.start, whole) {
        to
    } else {
        from
    };
    words[..from]
        .iter()
        .chain(&words[gone..])
        .for_each(|w| w.set(0));
}

#[cfg(target_os = "windows")]
pub fn release(words: &[Cell<u64>]) {
    // Typed same-thread Cell writes preserve the established live views.
    for word in words {
        word.set(0);
    }
}

impl Drop for Cells {
    fn drop(&mut self) {
        // SAFETY: the mapping is this value's own, and no borrow of it is left.
        unsafe { unmap(self.0, (self.1 + self.2) * 8) };
    }
}

/// A zeroed table whose pages are committed as they are touched.
pub struct Table<T>(*mut T, usize);

// SAFETY: it holds atomics.
unsafe impl<T: Atomic> Sync for Table<T> {}
// SAFETY: it owns its mapping.
unsafe impl<T: Atomic> Send for Table<T> {}

/// # Safety
/// All zeros is a value of the type, which threads may share.
pub unsafe trait Atomic {}
// SAFETY: it is so.
unsafe impl Atomic for AtomicU64 {}

pub fn zeroed<T: Atomic>(len: usize) -> Option<Table<T>> {
    reserve(len).map(|base| Table(base, len))
}

impl<T: Atomic> std::ops::Deref for Table<T> {
    type Target = [T];
    #[inline(always)]
    fn deref(&self) -> &[T] {
        // SAFETY: the mapping lives as long as `self`, and all zeros is such a value.
        unsafe { std::slice::from_raw_parts(self.0, self.1) }
    }
}

impl<T> Drop for Table<T> {
    fn drop(&mut self) {
        // SAFETY: the mapping is this value's own, and no borrow of it is left.
        unsafe { unmap(self.0, self.1 * size_of::<T>()) };
    }
}

#[inline(always)]
pub fn prefetch<T>(it: &T) {
    fetch(std::ptr::from_ref(it));
}

#[inline(always)]
fn fetch<T>(_at: *const T) {
    #[cfg(target_arch = "x86_64")]
    // SAFETY: a hint, which reads nothing.
    unsafe {
        use std::arch::x86_64::{_MM_HINT_T0, _mm_prefetch};
        _mm_prefetch::<_MM_HINT_T0>(_at.cast())
    }
}

/// Words read as a type that is one word.
///
/// # Safety
/// The type is `repr(transparent)` over `u32`.
pub unsafe trait Word: Copy {}
// SAFETY: `ids!` makes it so.
unsafe impl Word for crate::term::Tm {}
// SAFETY: the same.
unsafe impl Word for crate::term::Name {}
// SAFETY: the same.
unsafe impl Word for crate::term::Level {}

#[inline(always)]
pub fn words_as<T: Word>(w: &[u32]) -> &[T] {
    // SAFETY: the layouts are the same.
    unsafe { std::slice::from_raw_parts(w.as_ptr().cast(), w.len()) }
}

#[inline(always)]
pub fn as_words<T: Word>(w: &[T]) -> &[u32] {
    // SAFETY: the layouts are the same.
    unsafe { std::slice::from_raw_parts(w.as_ptr().cast(), w.len()) }
}

/// A machine, kept together with what it borrows, which is dropped after it.
pub struct Tied(
    Box<Machine<'static>>,
    #[expect(dead_code)] Box<Memory>,
    Arc<Globals>,
    /// the words of its heap
    usize,
);

// SAFETY: the machine and the memory, which it alone borrows, move together; the tables are `Sync`.
unsafe impl Send for Tied {}

impl Tied {
    /// With a heap of so many words. None: the address space is not to be had, or the session's machines would take
    /// more than half of it. For a heap past 2³² words it counts as 128 TiB at most, which is what systems give.
    pub fn new(g: Arc<Globals>, words: usize) -> Option<Tied> {
        // The normal compatibility profile retains the combined baseline's
        // managed admission policy. The separately compiled strict profile
        // retains the exact earlier, more conservative aggregate limit.
        #[cfg(any(not(target_os = "windows"), antt_windows_strict))]
        let fits = {
            let bits = if words as u64 > 1 << 32 { 47 } else { 63 };
            let space = (address_space() as u64).min(1 << bits);
            move |all: usize| words <= 1 << 20 || (all + words) as u64 <= space / 2 / 14
        };
        #[cfg(all(target_os = "windows", not(antt_windows_strict)))]
        let fits = |all: usize| {
            words <= 1 << 20 || (all + words) as u64 <= win32::BACKING_CEILING as u64 / 14
        };
        (g.rooms
            .try_update(Relaxed, Relaxed, |all| fits(all).then_some(all + words)))
        .ok()?;
        let Some(memory) = Memory::new(words).map(Box::new) else {
            g.rooms.fetch_sub(words, Relaxed);
            return None;
        };
        // SAFETY: neither moves, both outlive the machine, and no borrow of them leaves `with`.
        let machine = unsafe { Machine::new(&*Arc::as_ptr(&g), &*std::ptr::from_ref(&*memory)) };
        Some(Tied(Box::new(machine), memory, g, words))
    }

    /// Another over the same tables, which takes this one's room among the terms.
    pub fn another(&mut self, words: usize) -> Option<Tied> {
        let mut other = Tied::new(self.2.clone(), words)?;
        std::mem::swap(&mut other.0.pen, &mut self.0.pen);
        Some(other)
    }

    pub fn with<R>(&mut self, f: impl for<'a> FnOnce(&mut Machine<'a>) -> R) -> R {
        f(&mut self.0)
    }

    pub fn meter(&mut self) -> &mut Meter {
        &mut self.0.meter
    }
}

impl Drop for Tied {
    fn drop(&mut self) {
        self.2.rooms.fetch_sub(self.3, Relaxed);
    }
}

#[cfg(target_os = "windows")]
mod win32 {
    #[cfg(not(all(target_arch = "x86_64", target_env = "msvc")))]
    compile_error!("bounded Judge backing currently supports Windows x64 MSVC only");

    use crate::windows_budget::{DiscoverError, ImmediateJob, SystemGeometry};
    use std::ffi::c_void;
    use std::mem::{size_of, zeroed};
    use std::ptr::null_mut;
    use std::sync::atomic::Ordering::{AcqRel, Acquire, Release};
    use std::sync::atomic::{AtomicBool, AtomicUsize};

    type Handle = *mut c_void;

    const MEM_COMMIT: u32 = 0x1000;
    const MEM_RESERVE: u32 = 0x2000;
    const MEM_RELEASE: u32 = 0x8000;
    const PAGE_NOACCESS: u32 = 1;
    const PAGE_READWRITE: u32 = 4;
    const MEM_PRIVATE: u32 = 0x20000;
    const EXTENDED_LIMITS: i32 = 9;
    const PROCESS_MEMORY_LIMIT: u32 = 0x0000_0100;
    const JOB_MEMORY_LIMIT: u32 = 0x0000_0200;

    #[cfg(antt_windows_strict)]
    pub(super) const BACKING_CEILING: usize = 256 << 20;
    #[cfg(not(antt_windows_strict))]
    pub(super) const BACKING_CEILING: usize = 768 << 20;
    static BACKED: AtomicUsize = AtomicUsize::new(0);

    #[repr(C)]
    struct Region {
        base: usize,
        allocation: usize,
        allocation_protect: u32,
        partition: u16,
        bytes: usize,
        state: u32,
        protect: u32,
        kind: u32,
    }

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
        assert!(size_of::<Region>() == 48);
        assert!(size_of::<SystemInfo>() == 48);
        assert!(size_of::<MemoryStatus>() == 64);
        assert!(size_of::<ProcessMemory>() == 80);
        assert!(size_of::<ExtendedLimits>() == 144);
    };

    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn VirtualAlloc(at: *mut c_void, bytes: usize, kind: u32, access: u32) -> *mut c_void;
        fn VirtualFree(at: *mut c_void, bytes: usize, kind: u32) -> i32;
        fn VirtualQuery(at: *const c_void, out: *mut Region, len: usize) -> usize;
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

    fn native_ok(code: i32, api: &'static str) -> Result<(), DiscoverError> {
        if code != 0 {
            return Ok(());
        }
        // SAFETY: reads the calling thread's error code immediately after the failed call.
        Err(DiscoverError::NativeCall(api, unsafe { GetLastError() }))
    }

    pub(super) fn system_geometry() -> SystemGeometry {
        // SAFETY: integer-only correctly laid out writable Win64 SYSTEM_INFO.
        let mut info: SystemInfo = unsafe { zeroed() };
        // SAFETY: writes only into `info`.
        unsafe { GetNativeSystemInfo(&mut info) };
        SystemGeometry {
            architecture: info.architecture,
            page_size: info.page_size,
            allocation_granularity: info.allocation_granularity,
            min_user_address: info.min_user_address,
            max_user_address: info.max_user_address,
        }
    }

    pub(super) fn memory_observation() -> Result<super::WindowsMemorySample, DiscoverError> {
        let mut status = MemoryStatus {
            len: size_of::<MemoryStatus>() as u32,
            ..Default::default()
        };
        // SAFETY: status is writable and carries the required native length.
        native_ok(
            unsafe { GlobalMemoryStatusEx(&mut status) },
            "GlobalMemoryStatusEx",
        )?;
        // SAFETY: retrieves the current process pseudohandle without owning or closing a handle.
        let proc = unsafe { GetCurrentProcess() };
        let mut memory = ProcessMemory {
            len: size_of::<ProcessMemory>() as u32,
            ..Default::default()
        };
        // SAFETY: the pseudohandle is valid and memory is a writable native record.
        native_ok(
            unsafe {
                K32GetProcessMemoryInfo(proc, &mut memory, size_of::<ProcessMemory>() as u32)
            },
            "K32GetProcessMemoryInfo",
        )?;
        if memory.private_commit == 0 {
            return Err(DiscoverError::Geometry);
        }
        let mut member = 0;
        // SAFETY: NULL queries membership in any job; `member` is writable.
        native_ok(
            unsafe { IsProcessInJob(proc, null_mut(), &mut member) },
            "IsProcessInJob",
        )?;
        let immediate_job_at_observation = if member != 0 {
            let mut limits = ExtendedLimits::default();
            let len = size_of::<ExtendedLimits>() as u32;
            let mut written = 0;
            // SAFETY: NULL queries only the immediate job into a valid writable record.
            native_ok(
                unsafe {
                    QueryInformationJobObject(
                        null_mut(),
                        EXTENDED_LIMITS,
                        (&raw mut limits).cast(),
                        len,
                        &mut written,
                    )
                },
                "QueryInformationJobObject",
            )?;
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
        Ok(super::WindowsMemorySample {
            private_commit: memory.private_commit,
            reported_commit_limit: status.reported_commit_limit,
            available_commit_hint: status.available_commit_hint,
            immediate_job_at_observation,
        })
    }

    pub(super) fn available() -> usize {
        BACKING_CEILING.saturating_sub(BACKED.load(Acquire))
    }

    fn native_page() -> Option<usize> {
        crate::windows_budget::native_page_size()
    }

    pub(super) fn page() -> usize {
        native_page().expect("existing backing has validated Win64 page geometry")
    }

    fn rounded(bytes: usize) -> Option<usize> {
        let mask = native_page()? - 1;
        (bytes != 0)
            .then_some(bytes)?
            .checked_add(mask)
            .map(|n| n & !mask)
    }

    fn verified(base: *mut u8, start: usize, len: usize) -> bool {
        let Some(end) = start.checked_add(len) else {
            return false;
        };
        let mut cur = start;
        while cur < end {
            // SAFETY: VirtualQuery observes address state without touching the region.
            let mut q: Region = unsafe { zeroed() };
            // SAFETY: writes only into `q` with exact struct size.
            if unsafe {
                VirtualQuery(
                    std::ptr::without_provenance::<c_void>(cur),
                    &mut q,
                    size_of::<Region>(),
                )
            } != size_of::<Region>()
            {
                return false;
            }
            let Some(next) = q.base.checked_add(q.bytes) else {
                return false;
            };
            if q.allocation != base.addr()
                || q.state != MEM_COMMIT
                || q.protect != PAGE_READWRITE
                || q.kind != MEM_PRIVATE
                || q.base > cur
                || next <= cur
            {
                return false;
            }
            cur = next.min(end);
        }
        true
    }

    fn charge(bytes: usize) -> Option<()> {
        BACKED
            .try_update(AcqRel, Acquire, |before| {
                before.checked_add(bytes).filter(|&n| n <= BACKING_CEILING)
            })
            .ok()?;
        Some(())
    }

    pub(super) fn map(bytes: usize) -> Option<*mut u8> {
        let charge_bytes = rounded(bytes)?;
        charge(charge_bytes)?;
        // SAFETY: a fresh, completely committed, non-executable private allocation.
        let p = unsafe {
            VirtualAlloc(
                null_mut(),
                charge_bytes,
                MEM_RESERVE | MEM_COMMIT,
                PAGE_READWRITE,
            )
        }
        .cast::<u8>();
        if p.is_null() {
            BACKED.fetch_sub(charge_bytes, AcqRel);
            return None;
        }
        if !verified(p, p.addr(), charge_bytes) {
            // SAFETY: no reference was constructed; this is the exact new base.
            unsafe { unmap(p, bytes) };
            return None;
        }
        Some(p)
    }

    /// Exact original base and byte geometry of an allocation returned by `map`.
    /// No local or shared reader may outlive this owner operation.
    pub(super) unsafe fn unmap(base: *mut u8, bytes: usize) {
        let charge = rounded(bytes).expect("original backing extent");
        // SAFETY: caller vouches for the final owner and original Win32 base.
        if unsafe { VirtualFree(base.cast(), 0, MEM_RELEASE) } == 0 {
            std::process::abort();
        }
        let before = BACKED.fetch_sub(charge, AcqRel);
        assert!(before >= charge);
    }

    /// Owns a single stable virtual reservation for the ordinary shared `Words`
    /// arena. The uncommitted tail is reserved `PAGE_NOACCESS` and holds no live
    /// Rust references; growth only commits never-published pages.
    pub(super) struct WordPages {
        root: *mut u8,
        reserved: usize,
        committed: AtomicUsize,
        failed_verification: AtomicBool,
    }

    impl WordPages {
        pub(super) fn new(initial: usize, maximum: usize) -> Option<Self> {
            let reserved = rounded(maximum)?;
            // SAFETY: reserved PAGE_NOACCESS; no access to this uncommitted range is published.
            let root = unsafe { VirtualAlloc(null_mut(), reserved, MEM_RESERVE, PAGE_NOACCESS) }
                .cast::<u8>();
            if root.is_null() {
                return None;
            }
            let owner = Self {
                root,
                reserved,
                committed: AtomicUsize::new(0),
                failed_verification: AtomicBool::new(false),
            };
            owner.grow(0, initial).then_some(owner)
        }

        pub(super) fn base(&self) -> *mut u8 {
            self.root
        }

        /// Caller serializes activity with `Words`' growth lock and publishes the
        /// updated mask only afterward. Failed verification is irreversible for
        /// this owner; its backing stays charged until `Drop`.
        pub(super) fn grow(&self, from: usize, to: usize) -> bool {
            let Some(start) = (if from == 0 { Some(0) } else { rounded(from) }) else {
                return false;
            };
            let Some(end) = rounded(to) else {
                return false;
            };
            if from != start
                || to != end
                || end <= start
                || end > self.reserved
                || self.failed_verification.load(Acquire)
                || self.committed.load(Acquire) != start
            {
                return false;
            }
            let amount = end - start;
            if charge(amount).is_none() {
                return false;
            }
            let at = self.root.wrapping_add(start);
            // SAFETY: exact uncommitted page-aligned tail of the live reservation.
            let got =
                unsafe { VirtualAlloc(at.cast(), amount, MEM_COMMIT, PAGE_READWRITE) }.cast::<u8>();
            if got.is_null() {
                BACKED.fetch_sub(amount, AcqRel);
                return false;
            }
            if got != at {
                std::process::abort();
            }
            self.committed.store(end, Release);
            if !verified(self.root, at.addr(), amount) {
                self.failed_verification.store(true, Release);
                return false;
            }
            true
        }
    }

    impl Drop for WordPages {
        fn drop(&mut self) {
            // SAFETY: original reservation base after all references have ended.
            if unsafe { VirtualFree(self.root.cast(), 0, MEM_RELEASE) } == 0 {
                std::process::abort();
            }
            let used = *self.committed.get_mut();
            let before = BACKED.fetch_sub(used, AcqRel);
            assert!(before >= used);
        }
    }

    #[cfg(test)]
    pub(crate) fn backed_bytes() -> usize {
        BACKED.load(Acquire)
    }

    #[cfg(test)]
    pub(crate) struct FixtureBallast(*mut u8, usize);

    #[cfg(test)]
    pub(crate) fn ballast(bytes: usize) -> Option<FixtureBallast> {
        map(bytes).map(|base| FixtureBallast(base, bytes))
    }

    #[cfg(test)]
    impl Drop for FixtureBallast {
        fn drop(&mut self) {
            // SAFETY: no references are exposed by this test-only owned ballast.
            unsafe { unmap(self.0, self.1) }
        }
    }

    #[cfg(test)]
    pub(crate) mod fixture_job {
        use super::*;

        #[link(name = "kernel32")]
        unsafe extern "system" {
            fn CreateJobObjectW(attrs: *mut c_void, name: *const u16) -> Handle;
            fn SetInformationJobObject(
                job: Handle,
                kind: i32,
                info: *const c_void,
                len: u32,
            ) -> i32;
            fn AssignProcessToJobObject(job: Handle, process: Handle) -> i32;
            fn CloseHandle(handle: Handle) -> i32;
        }

        pub(crate) struct Job(Handle);

        impl Job {
            pub(crate) fn new() -> Result<Self, DiscoverError> {
                // SAFETY: null attributes and name create an anonymous private handle.
                let raw = unsafe { CreateJobObjectW(null_mut(), std::ptr::null()) };
                native_ok(i32::from(!raw.is_null()), "CreateJobObjectW")?;
                Ok(Self(raw))
            }

            pub(crate) fn attach_current_process(&self) -> Result<(), DiscoverError> {
                // SAFETY: keeps the Job handle alive and uses only this process pseudohandle.
                native_ok(
                    unsafe { AssignProcessToJobObject(self.0, GetCurrentProcess()) },
                    "AssignProcessToJobObject",
                )
            }

            pub(crate) fn cap(&self, bytes: usize) -> Result<(), DiscoverError> {
                assert!(bytes > 0);
                let mut info = ExtendedLimits::default();
                info.basic.flags = PROCESS_MEMORY_LIMIT;
                info.process_memory = bytes;
                let len = size_of::<ExtendedLimits>() as u32;
                // SAFETY: well-sized native structure supplied for this live Job.
                native_ok(
                    unsafe {
                        SetInformationJobObject(
                            self.0,
                            EXTENDED_LIMITS,
                            (&raw const info).cast(),
                            len,
                        )
                    },
                    "SetInformationJobObject",
                )?;
                let mut got = ExtendedLimits::default();
                let mut written = 0;
                // SAFETY: queries this explicit Job into an initialized record.
                native_ok(
                    unsafe {
                        QueryInformationJobObject(
                            self.0,
                            EXTENDED_LIMITS,
                            (&raw mut got).cast(),
                            len,
                            &mut written,
                        )
                    },
                    "QueryInformationJobObject",
                )?;
                if written != len
                    || got.basic.flags & PROCESS_MEMORY_LIMIT == 0
                    || got.process_memory != bytes
                {
                    return Err(DiscoverError::InvalidJobLimits);
                }
                Ok(())
            }
        }

        impl Drop for Job {
            fn drop(&mut self) {
                // SAFETY: original uniquely-owned Job handle, closed once.
                assert_ne!(unsafe { CloseHandle(self.0) }, 0);
            }
        }

        pub(crate) fn private_commit() -> usize {
            memory_observation()
                .expect("real Win32 process commit observation")
                .private_commit
        }
    }
}
