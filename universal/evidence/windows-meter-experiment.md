# Isolated Windows memory-meter experiment
Base: clean candidate `755c69f22d32bf734fa75b26e0af5a4d27de0871`. No changes to the Windows Judge,
CLI exposure, process-or-Job caps, startup gates, allocator, or `Cargo.lock`.

The Windows process query reports WorkingSetSize (resident bytes) and PrivateUsage
(private commit) separately. The polling watch uses the greater, never assuming a
missing sample means zero. A missing sample before spawn refuses admission; losing
one thereafter invokes the existing held shutdown callback with the documented
`u64::MAX` sentinel. Linux uses the existing Linux observations and behavior.
The polling observer is not a hard cap or a complete Job-hierarchy reading.

Acceptance: `cargo test --release --locked -p antt-meter -- --nocapture --test-threads=1`
on Windows Server 2025 with MSVC and on Ubuntu 24.04. The native test touches 64 MiB
of real memory, confirms the process private-commit increase, records real native
readings, and checks that the watcher observes a 32 MiB policy threshold exceeded.
Artifacts include exact case code, toolchain and logs, even when tests fail.

This experiment does **not** make either native CLI executable; its
`antt-process-sys` and `antt-appendvec` portability gates are unchanged.

Win32 references:
- [Process memory counters](https://learn.microsoft.com/en-us/windows/win32/api/psapi/ns-psapi-process_memory_counters_ex)
- [System and process memory availability](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/ns-sysinfoapi-memorystatusex)
