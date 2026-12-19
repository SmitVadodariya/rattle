// SPDX-License-Identifier: Apache-2.0
//! Windows-only backing for the oversized sparse test heap and auxiliary tables.
//! The normal allocator remains VirtualAlloc. No uncommitted pages in Rust slices.
use std::ffi::c_void;
use std::fs::OpenOptions;
use std::io;
use std::os::windows::fs::OpenOptionsExt;
use std::os::windows::io::{AsRawHandle, FromRawHandle, OwnedHandle};
use std::ptr::null_mut;
use std::sync::atomic::{AtomicUsize, Ordering};

const DELETE_ON_CLOSE: u32 = 0x04000000;
const FSCTL_SET_SPARSE: u32 = (9 << 16) | (49 << 2);
const PAGE_READWRITE: u32 = 4;
const FILE_MAP_WRITE: u32 = 2;

#[link(name = "kernel32")]
unsafe extern "system" {
    fn DeviceIoControl(file: *mut c_void, code: u32, input: *mut c_void, in_len: u32,
        output: *mut c_void, out_len: u32, used: *mut u32, overlapped: *mut c_void) -> i32;
    fn CreateFileMappingW(file: *mut c_void, security: *mut c_void, protect: u32,
        high: u32, low: u32, name: *const u16) -> *mut c_void;
    fn MapViewOfFile(mapping: *mut c_void, access: u32, high: u32, low: u32, size: usize) -> *mut c_void;
    fn UnmapViewOfFile(base: *const c_void) -> i32;
}

pub(super) fn map(size: usize) -> io::Result<*mut c_void> {
    static NEXT: AtomicUsize = AtomicUsize::new(0);
    let name = format!("antt-test-{}-{}.tmp", std::process::id(), NEXT.fetch_add(1, Ordering::Relaxed));
    let file = OpenOptions::new().create_new(true).read(true).write(true)
        .share_mode(0).custom_flags(DELETE_ON_CLOSE).open(std::env::temp_dir().join(name))?;
    let mut used = 0;
    // SAFETY: the live file is synchronous and used is a writable DWORD. A null
    // input selects sparse mode. Fail before enlarging if unsupported.
    if unsafe { DeviceIoControl(file.as_raw_handle(), FSCTL_SET_SPARSE, null_mut(), 0,
        null_mut(), 0, &mut used, null_mut()) } == 0 {
        return Err(io::Error::last_os_error());
    }
    file.set_len(size as u64)?;
    // SAFETY: unnamed mapping of the complete new file, opened for reading and writing.
    let handle = unsafe { CreateFileMappingW(file.as_raw_handle(), null_mut(), PAGE_READWRITE,
        0, 0, std::ptr::null()) };
    if handle.is_null() {
        return Err(io::Error::last_os_error());
    }
    // SAFETY: ownership of the non-null mapping handle was transferred above.
    let mapping = unsafe { OwnedHandle::from_raw_handle(handle) };
    // SAFETY: a writable view within that mapping. The view retains the underlying
    // object after both local handles close. Cells unmaps it on drop.
    let ptr = unsafe { MapViewOfFile(mapping.as_raw_handle(), FILE_MAP_WRITE, 0, 0, size) };
    if ptr.is_null() {
        return Err(io::Error::last_os_error());
    }
    Ok(ptr)
}

pub(super) unsafe fn unmap(base: *const c_void) {
    // SAFETY: caller owns the original view and no borrows remain.
    assert_ne!(unsafe { UnmapViewOfFile(base) }, 0);
}
