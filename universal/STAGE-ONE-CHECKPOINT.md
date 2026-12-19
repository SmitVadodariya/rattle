# Stage 1 with a resumable frontend checkpoint

## What the previous run actually completed

[Run 50461026539](https://github.com/SmitVadodariya/rattle/actions/runs/50461026539/job/155700413571) passed Stage 0, wrote 76 named-crate modules and all 2,679 planned MIR module files, and reached the skipped-item reporting step. Its one-worker Stage 1 command then hit its explicit 330-minute cap (exit 124 at 13:25:59 UTC on 19 December 2026). The last heartbeat reported approximately 14.2 GiB RAM available, 3.0 GiB swap free, and 80 GiB disk free. No out-of-memory failure or Stage 1 executable was verified. These counts identify intermediate files, not a completed bootstrap.

The completed run has zero Actions artifacts. Its WORK files stayed on the ephemeral runner, so that particular run cannot be resumed. The upstream [reference driver](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/reference/stage0/stage0.sh) supports continuation with the same WORK. The upstream assembly script deliberately regenerates its own survey, layout and pieces on entry; do not assume a partially interrupted backend can resume at an arbitrary line.

## Retry started

[Run 50493443067](https://github.com/SmitVadodariya/rattle/actions/runs/50493443067), [workflow and harness commit ca9897e](https://github.com/SmitVadodariya/rattle/commit/ca9897e41fdbb441f3f96b2045efa68bfe270852), restarted from pinned sources at 13:31:40 UTC. It uses two standard, free Linux jobs in sequence, each subject to GitHub's [six-hour hosted job limit](https://docs.github.com/en/actions/reference/limits). Two AnTT workers are requested with the upstream 4 GiB per-worker budget and unchanged fallback to one worker. This is an optimization for parallel work; the speedup is not measured yet.

1. The frontend builds AnTT and the generated sources from pinned inputs, runs the original frontend, and stops at a successful phase boundary, after building Whole and the statics list. The workflow fingerprints and archives the named/MIR modules, other generated AnTT modules, static IDs and skipped report. There is no executable, checker cache, private data, or credentials in the artifact. The upload is retained for seven days.
2. The separate backend job downloads only the artifact with the frontend job's immutable ID in this same workflow run. Restore fails if the complete archive SHA-256, run or commit identity, rebuilt AnTT and generated-input fingerprints, allowed filenames, file counts, sizes, or any per-file digest differ. It uses a fresh job-local AnTT cache and the official assembly and final skipped/uncompiled allowlist gates; no checker trust shortcut is enabled.
3. A Stage 1 success requires an executable x86-64 ELF, recorded SHA-256, and an isolated no-argument CLI smoke test with the upstream usage text and expected status. It would not establish Stage 2, a compiler fixed point, or a proof of any specific program.

Both actual phase commands have a 310-minute bound inside their own runner budgets. Frontend completion and upload trigger the backend automatically. If the first phase stops prematurely, there is no verified completed checkpoint; if the second phase fails after successful handoff, the same-run artifact can support a later scoped backend retry where GitHub preserves the completed producer outputs. The full end-to-end handoff has not been validated until both job logs are available.

Prelaunch tests: the exact upstream frontend and backend text were checked unchanged in the generated driver, both generated Bash scripts parsed, the workflow's same-run dependency and time limits were checked, and the checkpoint verifier accepted a valid synthetic input while rejecting six malformed and mismatched inputs.

## Separate milestone 040 result

[Run 50484079743](https://github.com/SmitVadodariya/rattle/actions/runs/50484079743/job/155772228575) compiled a reduced driver with the original 040 scalar in 26m59.30s (3,848,544 KiB peak RSS; 544 MIR batches). The reference-built ELF exited zero in the cage, emitted exactly 65,585 lines and no stderr, and passed both byte comparison and the original independent comparator. Both stdout streams hashed to `9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da`. This did not execute the original std-linked program or use a self-hosted compiler.
