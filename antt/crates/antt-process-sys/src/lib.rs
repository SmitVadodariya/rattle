// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! The process-level system calls that std does not offer safely: an exit status in place of an abort where memory runs out
//! ([`exit_where_memory_ran_out`]), no huge pages ([`no_huge_pages`]), an exit that runs nothing more ([`exit_now`]), and two
//! questions about processes. Each unsafe block carries its safety argument; nothing here touches antt's own data.
#![allow(unsafe_code)]
#![deny(unsafe_op_in_unsafe_fn, clippy::undocumented_unsafe_blocks)]

#[cfg(all(windows, feature = "directory-identity"))]
pub mod directory_identity;

#[cfg(all(windows, feature = "native-lifecycle"))]
pub mod native_lifecycle;

#[cfg(all(windows, feature = "memory-telemetry"))]
pub mod memory_telemetry;

#[cfg(all(windows, feature = "process"))]
mod win32 {
    use std::ffi::c_void;

    type Handle = *mut c_void;

    const SYNCHRONIZE: u32 = 0x0010_0000;
    const WAIT_OBJECT_0: u32 = 0;
    const WAIT_TIMEOUT: u32 = 0x0000_0102;
    const ERROR_INVALID_PARAMETER: i32 = 87;

    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn GetCurrentProcess() -> Handle;
        fn TerminateProcess(process: Handle, exit_code: u32) -> i32;
        fn OpenProcess(desired_access: u32, inherit_handle: i32, process_id: u32) -> Handle;
        fn WaitForSingleObject(handle: Handle, milliseconds: u32) -> u32;
        fn CloseHandle(handle: Handle) -> i32;
    }

    struct HandleGuard(Handle);

    impl Drop for HandleGuard {
        fn drop(&mut self) {
            // SAFETY: owns the handle returned by `OpenProcess` and closes it once.
            unsafe { CloseHandle(self.0) };
        }
    }

    pub(super) fn exit_now(code: u8) -> ! {
        // SAFETY: terminates the current process immediately without running Rust destructors or atexit handlers.
        unsafe { TerminateProcess(GetCurrentProcess(), u32::from(code)) };
        std::process::abort()
    }

    pub(super) fn pid_alive(pid: u32) -> bool {
        if pid == 0 {
            return false;
        }
        // SAFETY: opens a non-inheritable synchronization handle to inspect exit state without modifying the process.
        let handle = unsafe { OpenProcess(SYNCHRONIZE, 0, pid) };
        if handle.is_null() {
            // Only ERROR_INVALID_PARAMETER proves no process has this PID; access-denied or unexpected errors are alive.
            return std::io::Error::last_os_error().raw_os_error() != Some(ERROR_INVALID_PARAMETER);
        }
        let guard = HandleGuard(handle);
        // SAFETY: `guard.0` is a valid live handle with `SYNCHRONIZE` access.
        match unsafe { WaitForSingleObject(guard.0, 0) } {
            WAIT_TIMEOUT => true,
            WAIT_OBJECT_0 => false,
            _ => true,
        }
    }
}

/// End this process NOW with `code`: no destructors, no atexit handlers, no flushing beyond what
/// the caller did. For a thread that must end the whole process (the watcher of what the process holds).
#[cfg(feature = "process")]
pub fn exit_now(code: u8) -> ! {
    #[cfg(unix)]
    // SAFETY: _exit never returns and touches no Rust state.
    unsafe {
        libc::_exit(i32::from(code))
    }
    #[cfg(windows)]
    win32::exit_now(code)
}

/// Install `handler` for `sig` (SIG_IGN, SIG_DFL or a function), asserting in debug builds that the
/// kernel accepted it.
#[cfg(all(unix, feature = "process"))]
fn set_signal(sig: libc::c_int, handler: libc::sighandler_t) {
    // SAFETY: signal(2) with a valid disposition; installing one has no memory preconditions
    // (what a HANDLER may do is argued where the handler is defined).
    let previous = unsafe { libc::signal(sig, handler) };
    debug_assert_ne!(previous, libc::SIG_ERR, "signal({sig}) refused");
}

/// From now on, a thread that aborts the process while its `errno` says "out of memory" writes `says` to standard error
/// and ends the process with status `code`, where the process would die of SIGABRT (a shell shows that as 134).
///
/// Where code that cannot go on without memory is refused it (a `Vec` that grows, a `Box`, a `String`), Rust prints
/// "memory allocation of N bytes failed" and aborts. Stable Rust offers no hook there, so the abort's signal is caught.
/// `abort(3)` raises it on the thread that calls it. What tells this abort from another is that thread's `errno`: the
/// system call that refused the allocator memory left ENOMEM there, and between the refusal and the abort Rust as a
/// rule only writes its line. To look at each allocation's result instead can be made exact, and was measured: about one
/// instruction in a hundred more, in every run.
///
/// Any other abort kills the process by the signal, as before: a bug in the program, a SIGABRT sent from outside.
///
/// The test is not exact, either way. It can miss: if Rust's line cannot be written (standard error is closed, or its
/// reader has gone), or Rust prints a backtrace after it (RUST_BACKTRACE is set), or the allocator refuses a size without asking the system, `errno` says something else, and the
/// process dies of the signal as before. And it can take too much: `errno` keeps its value until something else on the
/// thread sets it, so an abort after a refusal that the thread recovered from (a `try_reserve` that failed) is taken
/// for want of memory if nothing has set it in between. Rust's own line above `says`, or its absence, still tells the
/// two apart.
///
/// Forked children inherit the handler, and the forking thread's `errno`. Call it once; a second call changes nothing.
///
/// On Windows this is a conservative no-op because the UCRT does not expose an async-signal-safe `ENOMEM` discriminator
/// matching POSIX `SIGABRT`; ordinary abort status is never rewritten into an out-of-memory verdict.
#[cfg(feature = "process")]
pub fn exit_where_memory_ran_out(code: u8, says: &'static str) {
    #[cfg(unix)]
    {
        static ENDS: std::sync::OnceLock<(u8, &'static str)> = std::sync::OnceLock::new();
        if ENDS.set((code, says)).is_err() {
            return;
        }
        extern "C" fn on_abort(_: libc::c_int) {
            // (it reads the calling thread's errno and allocates nothing)
            let refused = std::io::Error::last_os_error().raw_os_error() == Some(libc::ENOMEM);
            if refused && let Some((code, says)) = ENDS.get() {
                // SAFETY: write and _exit are async-signal-safe (OnceLock::get is an acquire load of an initialized
                // cell); `says` is a static string, read for its own length; _exit never returns.
                unsafe {
                    libc::write(2, says.as_ptr().cast(), says.len());
                    libc::_exit(i32::from(*code));
                }
            }
            // SAFETY: signal and raise are async-signal-safe. The signal takes its default course.
            unsafe {
                libc::signal(libc::SIGABRT, libc::SIG_DFL);
                libc::raise(libc::SIGABRT);
            }
        }
        set_signal(
            libc::SIGABRT,
            on_abort as extern "C" fn(libc::c_int) as libc::sighandler_t,
        );
    }
    #[cfg(windows)]
    let _ = (code, says);
}

/// From now on the system gives this process no transparent huge pages, even where its allocator asks for them.
/// Children inherit this. Where the system refuses the call, or is not Linux, nothing changes.
#[cfg(feature = "process")]
pub fn no_huge_pages() {
    #[cfg(target_os = "linux")]
    {
        let (on, unused): (libc::c_ulong, libc::c_ulong) = (1, 0);
        // SAFETY: the call takes and returns plain numbers and touches no memory of ours.
        unsafe { libc::prctl(libc::PR_SET_THP_DISABLE, on, unused, unused, unused) };
    }
}

/// Whether another process group is in the foreground of standard error's terminal.
/// On Windows, POSIX terminal foreground process groups do not exist, so this returns `false`.
#[cfg(feature = "process")]
pub fn is_a_background_job() -> bool {
    #[cfg(unix)]
    {
        // SAFETY: both calls take and return plain numbers and touch no memory of ours.
        let (in_front, own) = unsafe { (libc::tcgetpgrp(libc::STDERR_FILENO), libc::getpgrp()) };
        in_front != -1 && in_front != own
    }
    #[cfg(windows)]
    false
}

/// Whether a process with this id exists right now (`kill(pid, 0)`: no signal is sent on Unix;
/// `OpenProcess(SYNCHRONIZE)` and `WaitForSingleObject(0)` on Windows). A process of another user's
/// counts as existing (`EPERM` on Unix, `ERROR_ACCESS_DENIED` on Windows).
#[cfg(feature = "process")]
pub fn pid_alive(pid: u32) -> bool {
    #[cfg(unix)]
    {
        let Ok(pid) = libc::pid_t::try_from(pid) else {
            return false;
        };
        if pid <= 0 {
            return false;
        }
        // SAFETY: kill with signal 0 performs only the existence and permission check.
        let r = unsafe { libc::kill(pid, 0) };
        r == 0 || std::io::Error::last_os_error().raw_os_error() == Some(libc::EPERM)
    }
    #[cfg(windows)]
    win32::pid_alive(pid)
}

#[cfg(all(test, feature = "process"))]
mod tests {
    use super::*;

    #[test]
    fn zero_pid_is_not_alive_and_current_process_is_alive() {
        assert!(!pid_alive(0));
        assert!(pid_alive(std::process::id()));
    }
}
