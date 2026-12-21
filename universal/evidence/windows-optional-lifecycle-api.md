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
