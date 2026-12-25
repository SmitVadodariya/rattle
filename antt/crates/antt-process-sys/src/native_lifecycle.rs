// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! Narrow Windows lifecycle APIs for an experimental future CLI caller.
//! A process lookup is not proof of who created a cache entry. Fast self-exit
//! is separate from allocator failure classification or foreground policy.
#![cfg(windows)]
#![deny(unsafe_op_in_unsafe_fn, clippy::undocumented_unsafe_blocks)]

use std::ffi::c_void;
use std::ptr::NonNull;

const SYNCHRONIZE: u32 = 0x0010_0000;
const WAIT_OBJECT_0: u32 = 0;
const WAIT_TIMEOUT: u32 = 258;
const WAIT_FAILED: u32 = u32::MAX;
const NO_LAST_ERROR: u32 = 0;

#[link(name = "kernel32")]
unsafe extern "system" {
    fn OpenProcess(access: u32, inheritable: i32, id: u32) -> *mut c_void;
    fn WaitForSingleObject(handle: *mut c_void, milliseconds: u32) -> u32;
    fn CloseHandle(handle: *mut c_void) -> i32;
    fn GetCurrentProcess() -> *mut c_void;
    fn TerminateProcess(process: *mut c_void, status: u32) -> i32;
}

/// What a zero-time Windows process-handle wait actually reported.
#[derive(Debug, Eq, PartialEq)]
pub enum Presence {
    /// PID 0 is not a supported caller process identifier.
    InvalidPid,
    /// The handle still referred to a nonsignaled process.
    Live,
    /// The handle was signaled. It gives no cached-entry creation identity.
    ExitedHeldObject,
    /// Lookup or wait could not establish status; preserve the OS value.
    Unknown(u32),
}

struct ProcessHandle(NonNull<c_void>);

fn last_error() -> u32 {
    std::io::Error::last_os_error()
        .raw_os_error()
        .map_or(NO_LAST_ERROR, |code| code as u32)
}

impl ProcessHandle {
    fn open(pid: u32) -> Result<Self, Presence> {
        if pid == 0 {
            return Err(Presence::InvalidPid);
        }
        // SAFETY: SYNCHRONIZE is read-only observation authority for a wait;
        // no process-memory, termination or inherited access is requested.
        let handle = unsafe { OpenProcess(SYNCHRONIZE, 0, pid) };
        NonNull::new(handle)
            .map(Self)
            .ok_or_else(|| Presence::Unknown(last_error()))
    }

    fn observe(&self) -> Presence {
        // SAFETY: owns a real SYNCHRONIZE handle for the full zero-duration wait.
        match unsafe { WaitForSingleObject(self.0.as_ptr(), 0) } {
            WAIT_OBJECT_0 => Presence::ExitedHeldObject,
            WAIT_TIMEOUT => Presence::Live,
            WAIT_FAILED => Presence::Unknown(last_error()),
            other => Presence::Unknown(other),
        }
    }
}

impl Drop for ProcessHandle {
    fn drop(&mut self) {
        // SAFETY: this unique owned handle has not already been closed.
        let closed = unsafe { CloseHandle(self.0.as_ptr()) };
        debug_assert_ne!(closed, 0);
    }
}

/// Query with only SYNCHRONIZE access. No result here authorizes deleting
/// a cache entry or identifies the cause of an exit.
pub fn observe_pid(pid: u32) -> Presence {
    match ProcessHandle::open(pid) {
        Ok(v) => v.observe(),
        Err(v) => v,
    }
}

/// Terminate only the current process, immediately. Callers are responsible
/// for emitting and flushing their own diagnostic before invoking it.
pub fn exit_now_this_process(status: u32) -> ! {
    // SAFETY: the handle is the OS pseudo-handle of *this* process only.
    // Terminating itself cannot change another process's attributes.
    unsafe { TerminateProcess(GetCurrentProcess(), status) };
    // Success must not return. If the OS refused, never resume interrupted work.
    std::process::abort();
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{BufRead, BufReader, Read, Write};
    use std::path::PathBuf;
    use std::process::{Command, Stdio};
    use std::sync::OnceLock;

    fn keep_entry(observation: &Presence) -> bool {
        // Explicit test-policy statement, not a new production deletion API.
        match observation {
            Presence::InvalidPid
            | Presence::Live
            | Presence::ExitedHeldObject
            | Presence::Unknown(_) => true,
        }
    }

    // `atexit` is defined locally in `msvcrt.lib(utility.obj)` rather than
    // imported from `ucrt`, so declaring it under `#[link(name = "ucrt")]`
    // triggers MSVC warning LNK4217.
    unsafe extern "C" {
        fn atexit(callback: extern "C" fn()) -> i32;
    }

    #[link(name = "ucrt")]
    unsafe extern "C" {
        #[link_name = "exit"]
        fn crt_exit(status: i32) -> !;
    }

    static CRT_MARKER: OnceLock<PathBuf> = OnceLock::new();

    extern "C" fn mark_crt_exit() {
        if let Some(path) = CRT_MARKER.get() {
            // Never unwind through the CRT callback.
            let _ = std::fs::write(path, b"CRT_ATEXIT");
        }
    }

    struct DropMarker(PathBuf);
    impl Drop for DropMarker {
        fn drop(&mut self) {
            let _ = std::fs::write(&self.0, b"RUST_DROP");
        }
    }

    #[ignore = "spawned only as a disposable child by the two real tests"]
    #[test]
    fn fixture_child() {
        let mode = std::env::var("RATTLE_NATIVE_CHILD_MODE").unwrap();
        match mode.as_str() {
            "wait" => {
                println!("CHILD_READY");
                std::io::stdout().flush().unwrap();
                let mut byte = [0; 1];
                std::io::stdin().read_exact(&mut byte).unwrap();
                assert_eq!(byte, [42]);
            }
            "crt" | "immediate" => {
                let room = PathBuf::from(std::env::var_os("RATTLE_NATIVE_CHILD_ROOM").unwrap());
                CRT_MARKER.set(room.join("crt-marker")).unwrap();
                let _held = DropMarker(room.join("rust-marker"));
                // SAFETY: the initialized marker is process-local; the no-unwind
                // callback remains valid until child shutdown.
                assert_eq!(unsafe { atexit(mark_crt_exit) }, 0);
                println!("CHILD_READY_NON_MEMORY_CAUSE");
                std::io::stdout().flush().unwrap();
                if mode == "immediate" {
                    exit_now_this_process(37);
                }
                // Deliberate non-OOM exit with the CLI's historical status 3;
                // the status alone cannot identify allocation refusal.
                // SAFETY: CRT exit consumes this process only; the registered
                // handler above will be invoked by the positive control.
                unsafe { crt_exit(3) };
            }
            _ => panic!("unexpected child mode"),
        }
    }

    fn child(mode: &str) -> Command {
        let mut cmd = Command::new(std::env::current_exe().unwrap());
        cmd.args([
            "--ignored",
            "--exact",
            "native_lifecycle::tests::fixture_child",
            "--nocapture",
            "--test-threads=1",
        ]);
        cmd.env("RATTLE_NATIVE_CHILD_MODE", mode);
        cmd
    }

    #[test]
    fn alive_exited_and_unknown_never_authorize_stale_deletion() {
        let mut child = child("wait")
            .stdin(Stdio::piped())
            .stdout(Stdio::piped())
            .spawn()
            .unwrap();
        let mut out = BufReader::new(child.stdout.take().unwrap());
        let mut line = String::new();
        loop {
            line.clear();
            assert_ne!(
                out.read_line(&mut line).unwrap(),
                0,
                "child ended before ready"
            );
            if line.contains("CHILD_READY") {
                break;
            }
        }
        let pid = child.id();
        let handle = ProcessHandle::open(pid).expect("own child is observable for synchronize");
        let before = handle.observe();
        assert_eq!(before, Presence::Live);
        assert!(keep_entry(&before));
        child.stdin.take().unwrap().write_all(&[42]).unwrap();
        let status = child.wait().unwrap();
        assert!(status.success());
        let after = handle.observe();
        assert_eq!(after, Presence::ExitedHeldObject);
        assert!(keep_entry(&after));
        drop(handle);
        drop(child);
        let fresh = observe_pid(pid);
        assert!(keep_entry(&fresh));
        let synthetic_ambiguous = Presence::Unknown(5);
        assert!(keep_entry(&synthetic_ambiguous));
        assert_eq!(observe_pid(0), Presence::InvalidPid);
        println!(
            "native child PID {pid}, stdin=2a, exit=0, live={before:?}, retained_post_exit={after:?}, fresh_lookup={fresh:?}; explicit unknown control code=5 kept"
        );
    }

    struct Temp(PathBuf);
    impl Drop for Temp {
        fn drop(&mut self) {
            let _ = std::fs::remove_dir_all(&self.0);
        }
    }

    #[test]
    fn exact_self_exit_skips_cleanup_but_numeric_status_does_not_label_oom() {
        let root =
            Temp(std::env::temp_dir().join(format!("rattle-native-exit-{}", std::process::id())));
        std::fs::create_dir(&root.0).unwrap();
        for (mode, status, marker) in [("crt", 3, true), ("immediate", 37, false)] {
            let room = root.0.join(mode);
            std::fs::create_dir(&room).unwrap();
            let output = child(mode)
                .env("RATTLE_NATIVE_CHILD_ROOM", &room)
                .output()
                .unwrap();
            assert_eq!(output.status.code(), Some(status));
            assert!(
                String::from_utf8_lossy(&output.stdout).contains("CHILD_READY_NON_MEMORY_CAUSE")
            );
            assert!(!room.join("rust-marker").exists());
            assert_eq!(room.join("crt-marker").exists(), marker);
            if marker {
                assert_eq!(
                    std::fs::read(room.join("crt-marker")).unwrap(),
                    b"CRT_ATEXIT"
                );
            }
            let observed = format!(
                "native mode={mode} exit={status} rust_drop=false crt_atexit={marker} nonmemory_cause=true"
            );
            println!("{observed}");
            if let Some(path) = std::env::var_os("RATTLE_PROCESS_EVIDENCE_DIR") {
                let parent = PathBuf::from(path);
                std::fs::write(parent.join(format!("{mode}.stdout")), output.stdout).unwrap();
                std::fs::write(parent.join(format!("{mode}.stderr")), output.stderr).unwrap();
                std::fs::write(parent.join(format!("{mode}.txt")), observed).unwrap();
            }
        }
    }
}
