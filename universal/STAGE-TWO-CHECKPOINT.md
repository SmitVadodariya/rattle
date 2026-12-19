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

## First attempt: exact Stage 1 recovered; sandbox path stopped the first slice

The [recovery job in run 50525384083](https://github.com/SmitVadodariya/rattle/actions/runs/50525384083/job/155899757301) restored the earlier checkpoint and reproduced the Stage 1 compiler byte for byte. It uploaded the accepted compiler and three generated-source files as artifact `17327662049` (25,198,832 bytes, platform SHA-256 `2d515b1738efc3382630777b9a469f7919689a78aced655612e4864dd3bc5413`). The real [first slice](https://github.com/SmitVadodariya/rattle/actions/runs/50525384083/job/155924004945) independently downloaded and checked it. It stopped before compiling any crates: Bubblewrap could not traverse the runner's normal checkout path as UID 65534. No Stage 2 partial build was created.

[Retry 50536719985](https://github.com/SmitVadodariya/rattle/actions/runs/50536719985), [commit 6cdb38c](https://github.com/SmitVadodariya/rattle/commit/6cdb38c2986fa32894bb842a095cadce1a5fd286), pins that immutable compiler artifact instead of doing the Stage 1 reconstruction again. It copies the public pinned `rattle/` tree from the Git object database and four individually verified compiler/input files into a fresh traversable temporary directory. The original checkout, Git metadata, tokens, user home and other private paths are not mounted. Nothing changes their permissions. The first job executes a native canary as UID/GID 65534 on the staged source; it checks source read access with no write access, a writable isolated output, absence of tool credentials and runner-home paths, and no non-loopback network interface. It must pass on the real standard runner before either 360-minute compile slice can start. Both compile slices still attempt to save a verified completed prefix on controlled failure; an abrupt runner termination cannot be made to upload retroactively.

The [real retry gate](https://github.com/SmitVadodariya/rattle/actions/runs/50536719985/job/155935159487) passed at 20:36:23 UTC on 19 December 2026. It checked the prior ZIP digest, the compiler and generated input hashes before and after staging, and the sandbox canary. The newly verified handoff is artifact `17328943630`, 25,198,832 bytes; platform SHA-256 `acd0390396256e272880eb8e66fe5261905ac023bb85ee4a548d8ab698357bf9`. The [first compile slice](https://github.com/SmitVadodariya/rattle/actions/runs/50536719985/job/155935332240) then started automatically; Stage 2 is not complete at this point.

## Second attempt: compiler-sandbox gate passed; incorrect graph-size guard fixed

[Run 50536719985 first slice](https://github.com/SmitVadodariya/rattle/actions/runs/50536719985/job/155935332240) independently repeated the real sandbox gate and stopped before any crate invocation. The script enforced an unsubstantiated upper limit of 149 crates. The pinned upstream Stage 2 traversal contains exactly **209** distinct crates (2,166 dependency entries including implicit core dependencies), not Stage 1's 76 named crates. The branch-only orchestration was corrected; compiler and library source are unchanged.

[Run 50542433075](https://github.com/SmitVadodariya/rattle/actions/runs/50542433075), commit [c2d4368](https://github.com/SmitVadodariya/rattle/commit/c2d436882c6d2dfc38c480c3b7929ef03f7c8284), validates the exact dependency-ordered source plan (SHA-256 `a1f3770a45eff1660c94515c87435c92daf84ee9232dee449a1c11f496b4edcc`) rather than a guessed bound. It checks that output stems are unique and diagnostics name failures. The [new gate](https://github.com/SmitVadodariya/rattle/actions/runs/50542433075/job/155953060015) repeats the isolated public-source canary and then uses the verified Stage 1 ELF and original `source_step` commands inside that same cage to build `library/core` interface, codegen-interface, and baseline object. Only nonempty, digested real outputs pass. This core artifact is reused, not recompiled, by the first of four subsequent slices with 52, 53, 53 and 50 remaining crates. Each sealed output prefix feeds only its immediate next stage. No new Stage 1 reconstruction or fee-based runner is used.

The gate has 150 minutes total (125-minute command); subsequent compile jobs each have independent 360-minute standard-runner limits (325-minute commands, then checkpoint time); link has a 180-minute job with a bounded 145-minute command. Do not claim successful core, whole Stage 2 or Stage 3 before their respective checks pass. The live compiler gate started at 21:33:09 UTC on 19 December 2026.

## Next permissible stage

After Stage 2's link job verifies the x86-64 output and isolated CLI test, use the exact terminal artifact containing `rattle-stage2`, `antt-musl-image`, and `stage2-sha256.txt`. Check its run, GitHub digest, individual digests, source revision and machine constraints. The [pinned bootstrap](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap.sh) then calls `optimize` for Stage 3 with that Stage 2 compiler and links with the same image. Preserve the body and object phases, and gate their handoffs; do not launch Stage 3 from an incomplete or failed Stage 2. No Stage 3 run or timing claim yet.
