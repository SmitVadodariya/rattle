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

On the first [matrix run](https://github.com/SmitVadodariya/rattle/actions/runs/50859038023),
native MSVC passed all six tests. The unchanged Linux RSS test showed equal
readings of 3,059,712 bytes in its optimized build. Its allocation had no Rust-observable
contents before it was discarded. The follow-up keeps truly touched pages live through the
reading with a compiler barrier; it changes only that Linux test, not its 48 MiB threshold
or the Linux implementation. The first attempt and its failed control remain part of the
evidence.