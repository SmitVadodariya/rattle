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
