// SPDX-License-Identifier: Apache-2.0
//! A closed, ordinary MSVC process. No effects on GitHub runner or parent jobs.
#[path = "../../../antt/crates/antt-values/src/raw/win32_cells.rs"]
mod cell_backend;
#[path = "../../../antt/crates/antt-values/src/raw/win32_table.rs"]
mod table_backend;
#[path = "../../../antt/crates/antt-values/src/raw/win32_words.rs"]
mod word_backend;
use std::sync::atomic::{AtomicU64, Ordering};
use std::ffi::c_void;
use std::io;
use std::ptr::NonNull;
unsafe extern "C" {
    fn cells_set_test_limit(bytes: usize) -> *mut c_void;
    fn cells_is_reserved_in(base: *const c_void, point: *const c_void) -> i32;
    fn cells_close_test_job(job: *mut c_void);
}
struct TestJob(NonNull<c_void>);
impl Drop for TestJob {
    fn drop(&mut self) {
        // SAFETY: handle opened by the test wrapper, owned only by Self.
        unsafe { cells_close_test_job(self.0.as_ptr()) }
    }
}
fn main() {
    let mib = 1usize << 20;
    // SAFETY: wrapper verifies the newly applied cap and our membership.
    let job = unsafe { cells_set_test_limit(64 * mib) };
    let _job = TestJob(NonNull::new(job).unwrap_or_else(|| panic!("could not install stricter test-only 64 MiB cap: {}", io::Error::last_os_error())));
    let word_base = word_backend::open(64*1024, 512*mib).expect("small real term prefix fits");
    // SAFETY: these are committed, aligned words in an exclusively owned live allocation.
    unsafe { word_base.cast::<u32>().write(0x9333) };
    assert!(!word_backend::commit_prefix(word_base,128*mib),"term store ignored OS cap");
    println!("Windows rejected 128 MiB shared term prefix: {}",io::Error::last_os_error());
    assert!(word_backend::commit_prefix(word_base,1024*1024));
    assert_eq!(unsafe {word_base.cast::<u32>().read()},0x9333);
    // Release rather than retaining a private mapping after the bounded control.
    unsafe{word_backend::close(word_base)};
    let tiny = table_backend::zeroed::<AtomicU64>(1024).expect("small table fits cap");
    tiny[37].store(2192, Ordering::Relaxed);
    assert!(table_backend::zeroed::<AtomicU64>(1 << 24).is_none(), "128 MiB fixed table bypassed job cap");
    println!("Windows rejected 128 MiB fixed atomic table: {}", io::Error::last_os_error());
    assert_eq!(tiny[37].load(Ordering::Relaxed), 2192);
    let cells = cell_backend::Cells::new(8192, 1 << 26).expect("64 KiB initial commit fits cap");
    let old = cells.room(); old.at(19).set(0xc0ffee);
    let base = old.all().as_ptr().cast::<c_void>();
    let probe = base.wrapping_byte_add(96*mib);
    // SAFETY: VirtualQuery inspects current-process metadata; does not dereference probe.
    assert_ne!(unsafe { cells_is_reserved_in(base, probe) }, 0, "constructor did not reserve a large enough range; fallback capacity is not a quota test");
    assert!(cells.wider(1 << 24).is_none(), "128 MiB commit should exceed the 64 MiB process cap");
    let why = io::Error::last_os_error();
    assert_ne!(why.raw_os_error(), Some(0), "no actual Windows commit failure");
    assert_eq!((old.at(19).get(), cells.room().all().len()), (0xc0ffee, 8192));
    assert_ne!(unsafe { cells_is_reserved_in(base, probe) }, 0, "failed transaction committed the distant page");
    let new = cells.wider(1<<17).expect("subsequent 1 MiB commit fits");
    assert_eq!(new.all().as_ptr().cast::<c_void>(), base);
    assert_eq!(new.at(19).get(), 0xc0ffee);
    assert_eq!(new.at((1<<17)-1).get(), 0);
    println!("Win32 refused 128 MiB inside an already reserved 512 MiB region under a verified 64 MiB per-process cap ({why}); original 64 KiB prefix unchanged; subsequent 1 MiB commit succeeded.");
}
