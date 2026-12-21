# Optional native Windows lifecycle APIs (experimental)
The standalone Windows/MSVC [contract probe](https://github.com/SmitVadodariya/rattle/actions/runs/50867192680)
passed 2/2 parent tests (one child-only helper is ignored by the parent harness
and run explicitly inside its children). A completed child remained only a
signaled object even in the fresh PID lookup. The deliberate non-memory CRT
exit returned 3 and fired the positive-control atexit callback; immediate
self-termination returned 37 and skipped that callback.

This branch places the two bounded APIs in the already designated
`antt-process-sys` OS boundary, behind the explicitly opt-in
`native-lifecycle` feature. The existing default `process` feature,
Unix behavior, lockfile, directory identity enforcement, CLI callers, and
proof/trust code remain untouched. Neither API permits arbitrary PID
termination, grants access to process memory, or authorizes stale deletion.

Stop before connecting this to the full CLI: a safe cache creation identity
policy, foreground progress policy, and trustworthy allocation-refusal
reporting are not implemented. The separate proved-store mapping link
blocker remains. This is not a release, default CLI port, or compiler proof.

## Verified optional boundary
[Run 50867467366](https://github.com/SmitVadodariya/rattle/actions/runs/50867467366)
on `b8e82300e6f17e5137b494717f36a75ee4cc1017`: Windows Server 2025
x64/MSVC passed the 3 focused tests for directory identity, child liveness,
and own abrupt exit, with one parent-ignored child fixture invoked by its two
parent tests. The Ubuntu default-process crate check passed unchanged.
On Windows, the actual test crate reported a test-only atexit linkage warning
`LNK4217`; the native control still fired on ordinary CRT exit and did not
fire on self-only immediate exit. This does not establish a warning-free
default native CLI link.

Original [Windows ZIP 17465932715](https://github.com/SmitVadodariya/rattle/actions/runs/50867467366/artifacts/17465932715)
SHA-256 `f6eedb92791c5e7c71cbec527737481a832a9c6256314aaa94f2b1237d5e748a`.
Original [Ubuntu ZIP 17467275394](https://github.com/SmitVadodariya/rattle/actions/runs/50867467366/artifacts/17467275394)
SHA-256 `bd5f588e0794ed7c7235bc941c9678dc5dd7334d53bb2679a9e127f785fc712d`.
