// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! Narrow Windows file-handle observations at the existing OS API boundary.
//! No process lifecycle, privilege change, or directory acquisition bypass.

use std::fs::{File, OpenOptions};
use std::io;
use std::os::windows::fs::OpenOptionsExt;
use std::os::windows::io::AsRawHandle;
use std::path::Path;

const FILE_READ_ATTRIBUTES: u32 = 0x80;
const FILE_SHARE_ALL: u32 = 7;
const FILE_FLAG_BACKUP_SEMANTICS: u32 = 0x02000000;
const FILE_ID_INFO_CLASS: i32 = 18;

#[repr(C)]
#[derive(Debug, Default, Eq, PartialEq)]
struct FileIdInfo {
    volume_serial: u64,
    id: [u8; 16],
}

#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetFileInformationByHandleEx(
        handle: *mut std::ffi::c_void,
        class: i32,
        output: *mut FileIdInfo,
        bytes: u32,
    ) -> i32;
}

/// Open an existing directory for attributes only. Allows rename while held;
/// no privilege is enabled and no data-writing access is requested.
pub fn open_directory(path: &Path) -> io::Result<File> {
    let mut options = OpenOptions::new();
    options
        .access_mode(FILE_READ_ATTRIBUTES)
        .share_mode(FILE_SHARE_ALL)
        .custom_flags(FILE_FLAG_BACKUP_SEMANTICS);
    let file = options.open(path)?;
    if !file.metadata()?.is_dir() {
        return Err(io::Error::new(
            io::ErrorKind::NotADirectory,
            "expected directory",
        ));
    }
    Ok(file)
}

fn identity(dir: &File) -> io::Result<FileIdInfo> {
    let mut info = FileIdInfo::default();
    let bytes = u32::try_from(std::mem::size_of::<FileIdInfo>())
        .map_err(|_| io::Error::other("unexpected FILE_ID_INFO size"))?;
    // SAFETY: dir remains open and owns the handle throughout the call.
    // FileIdInfo has the documented C layout and is valid/writable for bytes.
    let rc = unsafe {
        GetFileInformationByHandleEx(dir.as_raw_handle(), FILE_ID_INFO_CLASS, &mut info, bytes)
    };
    if rc == 0 {
        return Err(io::Error::last_os_error());
    }
    if info.id == [0; 16] {
        return Err(io::Error::other("zero or unsupported file identity"));
    }
    Ok(info)
}

/// Compare a fresh handle for the given path with a still-open directory
/// handle. Retrieval failure is an error, never equality.
pub fn stayed(dir: &File, path: &Path) -> io::Result<bool> {
    let candidate = open_directory(path)?;
    Ok(identity(dir)? == identity(&candidate)?)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::path::PathBuf;
    use std::sync::atomic::{AtomicU32, Ordering};

    struct Temp(PathBuf);

    impl Temp {
        fn new() -> Self {
            static NEXT: AtomicU32 = AtomicU32::new(0);
            let path = std::env::temp_dir().join(format!(
                "antt-dir-proof-{}-{}",
                std::process::id(),
                NEXT.fetch_add(1, Ordering::Relaxed)
            ));
            let _ = std::fs::remove_dir_all(&path);
            std::fs::create_dir(&path).unwrap();
            Self(path)
        }
    }

    impl Drop for Temp {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.0);
        }
    }

    #[test]
    fn held_directory_is_not_equal_to_a_replacement_at_same_path() {
        let work = Temp::new();
        let path = work.0.join("carried");
        let previous = work.0.join("previous");
        std::fs::create_dir(&path).unwrap();
        let original = open_directory(&path).unwrap();
        let start_id = identity(&original).unwrap();
        assert!(stayed(&original, &path).unwrap());

        std::fs::rename(&path, &previous).unwrap();
        assert!(!path.exists());
        assert_eq!(
            stayed(&original, &path).unwrap_err().kind(),
            io::ErrorKind::NotFound
        );
        assert!(stayed(&original, &previous).unwrap());

        std::fs::create_dir(&path).unwrap();
        let replacement = open_directory(&path).unwrap();
        let replacement_id = identity(&replacement).unwrap();
        assert_ne!(start_id, replacement_id);
        assert_eq!(start_id, identity(&original).unwrap());
        assert!(!stayed(&original, &path).unwrap());

        drop(replacement);
        std::fs::remove_dir(&path).unwrap();
        std::fs::write(&path, b"not a directory").unwrap();
        assert_eq!(
            stayed(&original, &path).unwrap_err().kind(),
            io::ErrorKind::NotADirectory
        );
        std::fs::remove_file(&path).unwrap();

        std::fs::rename(&previous, &path).unwrap();
        assert!(stayed(&original, &path).unwrap());
        assert_eq!(start_id, identity(&original).unwrap());
        println!(
            "held identity {start_id:?}; replacement {replacement_id:?}; same=true absent=NotFound \
             original_at_renamed_path=true replacement=false regular=NotADirectory restored=true"
        );
    }
}
