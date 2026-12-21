# Native CLI component integration probe
Clean source `755c69f22d32bf734fa75b26e0af5a4d27de0871`, plus the exact isolated native meter and reservation
component revisions that independently passed their Windows and Linux matrices.
No `antt-process-sys`, command-line contract, dependency, Judge,
release policy, or OS resource cap is changed. This is a build-only diagnostic;
no executable is published, and failure must remain visible. Meter values are
sampled observations, not an OS hard cap.

- Meter: [Windows 6 / Ubuntu 10](https://github.com/SmitVadodariya/rattle/actions/runs/50859308888)
- AppendVec: [Windows 18+2 / Ubuntu 17+2](https://github.com/SmitVadodariya/rattle/actions/runs/50859602545).
- Work that remains distinct: real process-policy primitives and explicit
  Windows terminal and allocation-failure semantics at the public CLI entry.
  Do not treat Windows job commit limits as Linux address space limits or
  reclassify an arbitrary abort as allocation refusal. The release gate and
  full compiler proof are separate.

## Observed terminal failure
[Run 50859906479, native job 156978676296](https://github.com/SmitVadodariya/rattle/actions/runs/50859906479/job/156978676296)
failed on tested commit `0e1d0e5ba687028144c6453a631bb1239540b8e0`. Cargo did not report
errors from either isolated meter or AppendVec component. There are three distinct remaining lanes:

| Lane | Actual build evidence | Boundary |
| --- | --- | --- |
| Process primitives | `antt-process-sys`: seven diagnostics in POSIX PID/group APIs, Windows ABI/return type of `_exit`, and CRT output argument typing. | Unknown process status must not permit stale-cache deletion. There must be no pretense that an arbitrary native CRT abort can be classified as OOM from stale errno. |
| File / interface layer | `antt-elab`: 11 diagnostics from Unix positioned reads and directory device/inode identity, including cascading type inference failures. | An apparent path or timestamp match isn't a stable identity. Rust Windows positioned reads mutate the cursor. Their isolated adapter is developed separately. |
| Independent kernel storage link | `antt-core`: link.exe 1120, with unresolved `mmap`, `munmap`, and `madvise` from `antt_proved_store::Heap` and the proved kernel's machine path. | The proven/store mapping needs its own Windows design; the AppendVec adapter does not establish the immutable proof kernel's storage contract or authorize a stub. |

[Original diagnostic ZIP 17462997406](https://github.com/SmitVadodariya/rattle/actions/runs/50859906479/artifacts/17462997406),
5,241 bytes, SHA-256 `7ff7a77910485b9c558224970bca896a57340467743bd232a9484f9ba6d7e7ac`.
