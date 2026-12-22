// Copyright 2026 Rattle Universal contributors
// SPDX-License-Identifier: Apache-2.0

//! Win32 cannot check out the literal asterisk in one historical override.
//! This is a bijection for that key: the physical spelling has a disjoint extension,
//! so an ordinary declaration named `pushout_iso-star` still uses its own .antt file.
//! All other module/key pairs retain their original spelling.
use std::path::{Path, PathBuf};

pub(crate) const MODULE: &str = "Cubical.Hits.Pushout.Properties";
pub(crate) const LOGICAL: &str = "pushout_iso*";
pub(crate) const PORTABLE: &str = "pushout_iso-star.override";

pub(crate) fn validate(root: &Path) -> Result<(), std::io::Error> {
    let folder = root.join(MODULE);
    // Existing POSIX user port trees with the original name remain valid, but two
    // inputs must not silently compete for the same logical declaration. Scan the
    // directory directly so Windows never sees a literal `*` lookup (error 123).
    let entries = match std::fs::read_dir(&folder) {
        Ok(entries) => entries,
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => return Ok(()),
        Err(e) => return Err(e),
    };
    let legacy_name = format!("{LOGICAL}.antt");
    let (mut has_portable, mut has_legacy) = (false, false);
    for entry in entries {
        let name = entry?.file_name();
        if name == std::ffi::OsStr::new(PORTABLE) {
            has_portable = true;
        } else if name == std::ffi::OsStr::new(&legacy_name) {
            has_legacy = true;
        }
    }
    if has_portable && has_legacy {
        return Err(std::io::Error::new(
            std::io::ErrorKind::InvalidData,
            format!(
                "two physical override files for {MODULE}/{LOGICAL}: keep only {PORTABLE} or {LOGICAL}.antt"
            ),
        ));
    }
    Ok(())
}

pub(crate) fn path(root: &Path, folder: &str, name: &str) -> PathBuf {
    let dir = root.join(folder);
    if folder == MODULE && name == LOGICAL {
        let path = dir.join(PORTABLE);
        if path.is_file() {
            return path;
        }
    }
    dir.join(format!("{name}.antt"))
}

pub(crate) fn key<'a>(folder: &str, file: &'a Path) -> Option<std::borrow::Cow<'a, str>> {
    if folder == MODULE && file.file_name()? == std::ffi::OsStr::new(PORTABLE) {
        return Some(std::borrow::Cow::Borrowed(LOGICAL));
    }
    if file.extension()? != "antt" {
        return None;
    }
    Some(file.file_stem()?.to_string_lossy())
}
