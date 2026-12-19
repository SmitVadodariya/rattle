# Stage 2 bootstrap continuation

## Accepted Stage 1 input

[Stage 1 run 50493443067](https://github.com/SmitVadodariya/rattle/actions/runs/50493443067) passed on 19 December 2026. Its frontend saved 76 named crates and 2,679 MIR modules in a 6,765-file artifact; its backend verified that checkpoint, emitted 418 executable pieces, passed the unchanged final gates and smoke-tested the compiler in isolation at 17:39:07 UTC. The executable SHA-256 was `afa2ab2610a69e38f57c0628b600283de3cd6e138a14242dfe8e93715982b764`. It is Stage 1 only; no proof or fixed point was asserted.

The prior run uploaded only its MIR checkpoint, GitHub artifact `17318199044`, not the compiler. The Stage 2 recovery job verifies the exact platform artifact ZIP digest `ae85961d566d64e484c86746311f68e20da5236dcf1a79e1870556db05b9d207`, then enforces the producer run, commit, checker/build identity and every original file digest. The prior frontend is not rerun. The backend rebuild must reproduce the Stage 1 executable above byte for byte before any later job can use it.

## Active Stage 2 run

[Run 50525384083](https://github.com/SmitVadodariya/rattle/actions/runs/50525384083) launched at 18:44:40 UTC on 19 December 2026, [experiment commit c1d1294](https://github.com/SmitVadodariya/rattle/commit/c1d12947038be15d7089f4bfa666faee76a14b01). All upstream sources are checked against commit `3237c1496bb7566637d2bacf51c67d8c984d4e56`; main, the Stage 1 branch, and independent research are unchanged. Four jobs use separate free standard runner windows:

| Job | Cap | Verified gate or handoff |
|---|---:|---|
| Recover exact Stage 1 | 190m job / 165m command | Prior checkpoint and exact rebuilt Stage 1 compiler, including compatible generated sources |
| Compile first slice | 360m job / 325m command | Exact first dependency-ordered crate outputs |
| Resume and compile second slice | 360m job / 325m command | Restore previous outputs; compile remaining crates, write the original AnTT shims/imports |
| Link and smoke-test Stage 2 | 180m job / 145m command | Verify complete compile checkpoint, build pinned Rust/musl image, link and smoke-test the full Stage 2 compiler |

The slices limit concurrency to two compiler processes per crate but retain the pinned original `source_step`, options, dependencies, and final link. The incoming build products are same-workflow only and checked against the expected member set and digests. Commands run with no network, no secrets, a read-only checkout and a confined build-output directory; a native canary verifies that boundary. Partial checkpoint upload attempts only use the completed crate prefix and never fulfill the next job's gate. A GitHub forced termination before salvage still cannot be resumed arbitrarily. Artifact retention is seven days.

Prelaunch validation: shell parsing; YAML dependency and permissions checks; positive and four negative transport tests covering wrong provenance, symbolic links, out-of-scope paths and missing members. At launch only the first job was observed running; do not call Stage 2 complete before the link/smoke and artifact upload succeed.

## Next permissible stage

After Stage 2's link job verifies the x86-64 output and isolated CLI test, use the exact terminal artifact containing `rattle-stage2`, `antt-musl-image`, and `stage2-sha256.txt`. Check its run, GitHub digest, individual digests, source revision and machine constraints. The [pinned bootstrap](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap.sh) then calls `optimize` for Stage 3 with that Stage 2 compiler and links with the same image. Preserve the body and object phases, and gate their handoffs; do not launch Stage 3 from an incomplete or failed Stage 2. No Stage 3 run or timing claim yet.
