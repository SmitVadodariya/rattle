# Stage 3: dev compiler from the verified Stage 2 binary

## Stage 2 accepted input

[Stage 2 link-only run 50552739740](https://github.com/SmitVadodariya/rattle/actions/runs/50552739740/job/155985260458) passed at 23:34:09 UTC on 19 December 2026. It verified all 629 checkpointed products, emitted an x86-64 ELF, and ran the compiler without arguments in the isolated cage. Its observed status was 1, stdout was empty, and stderr contained the expected usage line. It saved the compiler, exact runtime image, and SHA file as GitHub artifact `17335778447`, 70,900,908 bytes, platform ZIP SHA-256 `f4672e05e6584769203e8f6ef802dc3880bfb4d09f00774cae961b8879928dce`.

| Input | SHA-256 |
|---|---|
| Stage 2 compiler | `3afba12bb911d5190573d1c0f68495464d0339aaf7f8f4f2093ca90cd20c286c` |
| Rust/AnTT musl image | `9980da911864f150123f594c692a61f4950289f77c9c538c1fda1681ffd30e01` |
| Generated ABI listings | `2a5acb1debb093a7256479eb12e43102df1d85501e24e9b339b794a7b73a36c5` |
| Generated logic hashes | `180242328fc02ecc609820d0ad91d9f233a0bc90dbd76f1bfc8dd5a33c72cf61` |
| Generated source hash | `0e92310cc98ea6b5630f5d78793fa0ecbf5cb9357672d3daf4491f361fc95bf2` |

The generated source ZIP is independently pinned to the real earlier artifact `17331508346` and digest `66d055ee38e42732e5445887a08f53bea3c25ae77ebf3b120723fbe7da04c0c5`. The new reader accepts only exact archive member names and checks each selected digest. It extracts three public generated `.rt` files and does not extract, execute or reuse the Stage 1 compiler or any Stage 1-produced interface. The Stage 2 manifest and binary digests are cross-checked against the actual terminal runner output above.

## Started Stage 3

[Stage 3 run 50557296684](https://github.com/SmitVadodariya/rattle/actions/runs/50557296684) was queued at 00:05:14 UTC on 20 December 2026, at [dedicated branch commit c0ada5e](https://github.com/SmitVadodariya/rattle/commit/c0ada5e1339318d50139a175193d14a516fb629c). The [pinned upstream stage transition](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap.sh) uses the Stage 2 compiler for a normal dev build and the same image to link it. Original compiler source and options are unchanged.

1. A new free runner independently verifies both exact production inputs, runs the real bound-checking canary, and invokes the prior compiler for core bodies, interface and codegen-interface. It saves exact accepted inputs and the core outputs for the subsequent jobs. The launch job is limited to 150 minutes, with a 125-minute compile command.
2. Three dependency-ordered slices continue the pinned 209-crate plan, preserving complete, exact membership and hashes at each boundary. They use the upstream body/metadata commands with at most two compiler processes per crate.
3. Three parallel object shards consume the complete Stage 3 bodies and perform the upstream per-crate ordinary dev optimizer. No shard consumes another shard's object output. Each body/optimize runner has a 360-minute cap, with 325 minutes of active command time and a bounded attempt to save any completed prefix on controlled failure. Such partials are never automatically promoted. Artifact retention is seven days; abrupt runner loss cannot be resumed without a completed checkpoint.
4. The link job must verify all 209 disjoint object products, link the x86-64 compiler using the exact existing image, and pass the isolated CLI test, before preserving checked Stage 3 compiler/image/hash files. It has a 100-minute job cap and a 65-minute command cap. A failed CLI can retain an explicitly unvalidated candidate, which is neither a passed stage nor a later-stage input.

Trusted public source is staged into an isolated runner-owned tree, then mounted read-only into the unprivileged compiler cage. The runner checkout, credentials and home paths are not mounted; network is disabled and outputs go into one confined location. Four exact Git blobs were round-tripped and checked with full Python bytecode compilation, actual Bash syntax, C canary syntax, workflow topology and a malformed transport membership test before launch. Real first-consumer verification and Stage 3 success remain to be observed.

A Stage 3 binary and CLI smoke do **not** establish O3, a fixed point, or program verification. Do not advance to a later compilation stage on a failed run or unvalidated candidate.
