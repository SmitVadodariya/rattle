// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! Private file ownership for exact, offset-based archive reads.

use std::fs::{File, Metadata};
use std::io;

#[cfg(windows)]
use std::io::{Read, Seek, SeekFrom};
#[cfg(unix)]
use std::os::unix::fs::FileExt;
#[cfg(windows)]
use std::sync::Mutex;

#[derive(Debug)]
pub(super) struct InterfaceFile {
    #[cfg(unix)]
    file: File,
    #[cfg(windows)]
    file: Mutex<File>,
}

impl InterfaceFile {
    pub(super) fn new(file: File) -> Self {
        // The interface releases no duplicate OS handle after transferring the
        // File. On Windows, duplicates would share the underlying cursor.
        #[cfg(windows)]
        let file = Mutex::new(file);
        Self { file }
    }

    pub(super) fn metadata(&self) -> io::Result<Metadata> {
        #[cfg(windows)]
        let file = self
            .file
            .lock()
            .map_err(|_| io::Error::other("archive file lock poisoned"))?;
        #[cfg(unix)]
        let file = &self.file;
        file.metadata()
    }

    pub(super) fn read_exact_at(&self, to: &mut [u8], offset: u64) -> io::Result<()> {
        #[cfg(unix)]
        {
            // POSIX pread never uses or moves this file's cursor.
            self.file.read_exact_at(to, offset)
        }
        #[cfg(windows)]
        {
            // Windows seek_read changes the shared cursor. Serialize the whole
            // seek/read/restore while this file's handle is owned by the archive.
            let mut file = self
                .file
                .lock()
                .map_err(|_| io::Error::other("archive file lock poisoned"))?;
            if to.is_empty() {
                return Ok(());
            }
            let saved = file.stream_position()?;
            let reading = file
                .seek(SeekFrom::Start(offset))
                .and_then(|_| file.read_exact(to));
            let restoring = file.seek(SeekFrom::Start(saved)).map(|_| ());
            match (reading, restoring) {
                (Ok(()), Ok(())) => Ok(()),
                (Err(err), Ok(())) | (Ok(()), Err(err)) => Err(err),
                (Err(read_err), Err(restore_err)) => Err(io::Error::new(
                    read_err.kind(),
                    format!("{read_err}; cursor restore also failed: {restore_err}"),
                )),
            }
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{Seek, SeekFrom};
    use std::path::PathBuf;
    use std::sync::Arc;
    use std::sync::atomic::{AtomicU32, Ordering};

    struct Fixture(PathBuf);

    impl Fixture {
        fn create(data: &[u8]) -> Self {
            static NEXT: AtomicU32 = AtomicU32::new(0);
            let path = std::env::temp_dir().join(format!(
                "antt-interface-offset-{}-{}",
                std::process::id(),
                NEXT.fetch_add(1, Ordering::Relaxed)
            ));
            let mut file = File::options()
                .write(true)
                .create_new(true)
                .open(&path)
                .unwrap();
            use std::io::Write as _;
            file.write_all(data).unwrap();
            Self(path)
        }
    }

    impl Drop for Fixture {
        fn drop(&mut self) {
            std::fs::remove_file(&self.0).unwrap();
        }
    }

    #[test]
    fn exact_reads_do_not_move_cursor_even_on_unexpected_eof() {
        let f = Fixture::create(b"abcdefgh");
        let mut file = File::open(&f.0).unwrap();
        file.seek(SeekFrom::Start(5)).unwrap();
        // This observer (used ONLY in the test, never during a read) shares the
        // OS file cursor. Any failed cursor restoration is detectable.
        let mut observer = file.try_clone().unwrap();
        let file = InterfaceFile::new(file);
        let mut buf = [0u8; 4];
        file.read_exact_at(&mut buf, 2).unwrap();
        assert_eq!(&buf, b"cdef");
        assert_eq!(observer.stream_position().unwrap(), 5);
        assert_eq!(
            file.read_exact_at(&mut buf, 7).unwrap_err().kind(),
            io::ErrorKind::UnexpectedEof
        );
        assert_eq!(observer.stream_position().unwrap(), 5);
        file.read_exact_at(&mut [], 101).unwrap();
        assert_eq!(observer.stream_position().unwrap(), 5);
        assert_eq!(file.metadata().unwrap().len(), 8);
        println!(
            "cursor-and-eof: input=abcdefgh offset=2 exact=cdef offset=7 unexpected_eof cursor=5"
        );
    }

    #[test]
    fn eight_threads_read_exact_independent_offsets_from_one_file() {
        const LEN: usize = 128 * 1024;
        const WIDTH: usize = 37;
        const COUNT: usize = 256;
        let data = (0..LEN)
            .map(|i| ((i * 29 + 7) % 251) as u8)
            .collect::<Vec<_>>();
        let fixture = Fixture::create(&data);
        let file = Arc::new(InterfaceFile::new(File::open(&fixture.0).unwrap()));
        let outputs = (0..8)
            .map(|worker| {
                let file = file.clone();
                std::thread::spawn(move || {
                    let mut all = Vec::new();
                    for read in 0..COUNT {
                        let at = (worker * 4177 + read * 13441) % (LEN - WIDTH);
                        let mut observed = [0; WIDTH];
                        file.read_exact_at(&mut observed, at as u64).unwrap();
                        all.push((at, observed));
                    }
                    all
                })
            })
            .collect::<Vec<_>>();
        let mut observed = Vec::new();
        let mut expected = Vec::new();
        let mut offsets = String::new();
        for (worker, thread) in outputs.into_iter().enumerate() {
            for (read, (at, actual)) in thread.join().unwrap().into_iter().enumerate() {
                use std::fmt::Write as _;
                writeln!(&mut offsets, "{worker},{read},{at},{WIDTH}").unwrap();
                observed.extend_from_slice(&actual);
                expected.extend_from_slice(&data[at..at + WIDTH]);
            }
        }
        if let Some(dir) = std::env::var_os("RATTLE_FILE_EVIDENCE_DIR") {
            let dir = PathBuf::from(dir);
            std::fs::write(dir.join("exact-read-input.bin"), &data).unwrap();
            std::fs::write(dir.join("exact-read-expected.bin"), &expected).unwrap();
            std::fs::write(dir.join("exact-read-observed.bin"), &observed).unwrap();
            std::fs::write(
                dir.join("exact-read-offsets.csv"),
                format!("worker,read,offset,length\n{offsets}"),
            )
            .unwrap();
        }
        assert_eq!(observed.len(), 8 * COUNT * WIDTH);
        assert_eq!(observed, expected);
        println!("owned-file exactness: 8 threads; 2048 reads; width=37; 75776 exact output bytes");
    }
}
