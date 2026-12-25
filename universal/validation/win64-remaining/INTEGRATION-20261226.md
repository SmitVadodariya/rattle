# Isolated exact-main integration candidate (not approved for main)
Parent: 2cc62e4c6173dd9abad70bbe476d6b3f50c0515a (the verified compatibility baseline). Selected strict source: 1e8bf3c1ad1d89bea65335251ac8159e8f39e793. Original divergence common ancestor: fc205b02164ec9da293ab3cbd4064cf3781865ff. No whole experimental-branch merge.
 
Only the Judge code, typed/real resource tests, explicit compile-time profile selector, and dedicated evidence workflow have been ported. Existing default Windows 768 MiB aggregate admission, backing ceiling, startup tiers, and fixture-retry expectation are retained; the strict selection `RUSTFLAGS='--cfg antt_windows_strict'` uses the already tested 256 MiB backing and original aggregate admission. The initial startup thresholds remain those of main; strict ceiling never reaches the two compatibility-only upper tiers. No runtime profile toggle; no cap increased in strict. Linux ordinary path remains its original profile.

The source-level changes are not a full theorem. The prior isolated source passed both original suites at strict limits; this combined source is new and remains **unverified pending integration run and review**.

Acceptance requires all binaries in the original Judge compatibility suite, all eight actual Windows guard tests at both profiles, unchanged 32-case runs on both Windows profiles and Linux, and three typed source test families with exact inputs and complete output verdict/dependency bytes. Linux native versus independent plain and always-lowered audit must report differences rather than silently normalize them. End-to-end original fixture manifests and actual completed additive iteration counts must reconcile. The activation gate now insists on the six completed original calls (299999,299999,99999,99999,99999,99999), not merely starting the path.
 
The arithmetic additions exercise the exact immediate Nat boundary (2^63-1), ordinary big Nat fallback (2^63 and 2^65), and contextual neutrality after a positive prefix. Positive and contrary typed expectations use native Big Nat behavior; no external unverified fixtures.
 
The workflow records raw original evidence for each profile before a disposition. Nothing from this branch is on main. Preserve the previously verified source and evidence branches.
