# Rattle Universal research archive

Inventory against upstream baseline 3237c1496bb7566637d2bacf51c67d8c984d4e56. Independent research branch only; Thor's baseline and stage-one branches remain separate.

## Committed inventory
- [.github/workflows/independent-abi.yml](../.github/workflows/independent-abi.yml)
- [universal/evidence/ci-50456067459.txt](../universal/evidence/ci-50456067459.txt)
- [universal/research/002-assurance.md](../universal/research/002-assurance.md)
- [universal/research/003-wasm-smoke.cjs](../universal/research/003-wasm-smoke.cjs)
- [universal/research/004-wasm.cjs](../universal/research/004-wasm.cjs)
- [universal/research/005-wasm-memory.cjs](../universal/research/005-wasm-memory.cjs)
- [universal/research/006-wasm-store.cjs](../universal/research/006-wasm-store.cjs)
- [universal/research/007-wasm-control.cjs](../universal/research/007-wasm-control.cjs)
- [universal/research/008-wasm-i64.cjs](../universal/research/008-wasm-i64.cjs)
- [universal/research/009-wasm-differential.cjs](../universal/research/009-wasm-differential.cjs)
- [universal/research/010-wasm-mutation.cjs](../universal/research/010-wasm-mutation.cjs)
- [universal/research/011-wasm-survivors.cjs](../universal/research/011-wasm-survivors.cjs)
- [universal/research/012-wasm-calls.cjs](../universal/research/012-wasm-calls.cjs)
- [universal/research/013-rv64m-wasm.cjs](../universal/research/013-rv64m-wasm.cjs)
- [universal/research/014-rv64i.cjs](../universal/research/014-rv64i.cjs)
- [universal/research/015-arm64-cross.cjs](../universal/research/015-arm64-cross.cjs)
- [universal/research/016-arm64-loop.cjs](../universal/research/016-arm64-loop.cjs)
- [universal/research/017-cross-loop.cjs](../universal/research/017-cross-loop.cjs)
- [universal/research/017-cross-loop.md](../universal/research/017-cross-loop.md)
- [universal/research/018-abi.cjs](../universal/research/018-abi.cjs)
- [universal/research/019-emulate.py](../universal/research/019-emulate.py)
- [universal/research/020-extrema.cjs](../universal/research/020-extrema.cjs)
- [universal/research/021-provenance.cjs](../universal/research/021-provenance.cjs)
- [universal/research/022-simd.cjs](../universal/research/022-simd.cjs)
- [universal/research/023-review.md](../universal/research/023-review.md)
- [universal/research/024-loop.py](../universal/research/024-loop.py)
- [universal/research/025-rounding.py](../universal/research/025-rounding.py)
- [universal/research/026-evidence.md](../universal/research/026-evidence.md)
- [027-sc-litmus.cjs](research/027-sc-litmus.cjs)
- [028-tso-litmus.cjs](research/028-tso-litmus.cjs)
- [029-atomic-cas.cjs](research/029-atomic-cas.cjs)
- [030-wasm-atomics.cjs](research/030-wasm-atomics.cjs)
- [031-wasm-contention.cjs](research/031-wasm-contention.cjs)
- [032-replay.py](research/032-replay.py)
- [033-cross-atomics.cjs](research/033-cross-atomics.cjs)
- [034-message-passing.cjs](research/034-message-passing.cjs)

- [035-concurrent.c](research/035-concurrent.c)

- [036-vector.cjs](research/036-vector.cjs)

## Vector arithmetic with partial groups

Run `node universal/research/036-vector.cjs` with Node, both cross-binutils packages and qemu-user. Local runs can skip missing assemblers. CI requires all five configurations. [Run](https://github.com/SmitVadodariya/rattle/actions/runs/50462035627) and [release](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50462035627-1) include inputs, expected and observed bytes, WASM module, assembly, objects and ELF programs under 036.

Each lane computes (A + B) × B modulo 2^32. A BigInt reference computes the exact expression before truncation. One row per length from 0 through 65 holds A, B and output in three 288-byte regions. Full-buffer comparison checks 57,024 bytes including padding and inputs. Small rows use boundary values and longer rows add seeded inputs.

For a length of five, NEON processes four lanes and finishes with one scalar operation. WASM uses a padded scratch vector and JavaScript copies only active output lanes. RVV advances by the actual lane count returned by vsetvli. CI requests 128, 256 and 512-bit VLEN. These are different ways to handle the same tail. Guards detect changed bytes, not all out-of-range reads.

Local WASM negative controls replaced multiply with add, forced a full final copy and displaced output by one lane. They failed at byte offsets 1440, 1444 and 1440 respectively. This compares standalone kernels under Node and QEMU. It does not test compiler-generated Rattle code, performance or native vector hardware.

## Native ARM64 replay and compiler readiness

The [workflow](../.github/workflows/independent-abi.yml) downloads the original artifact onto a GitHub-hosted ubuntu-24.04-arm VM, verifies the source commit and checksums, and requires aarch64 from uname. It executes the unchanged 033, 035 and 036 ELF files directly. The deterministic outputs must agree byte for byte with both QEMU and the expected files. For the threaded test the scheduler can differ, so compare each nonempty outcome with model 034 instead of comparing histograms.

[Native run 50462323954](https://github.com/SmitVadodariya/rattle/actions/runs/50462323954/job/155704723556) reported Neoverse-V3. Both deterministic binaries matched. Five trials each sampled 131,072 slots per mode. All three stale observations were in W0R0 in trial 3. The archived row in [release](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50462323954-1) file 037/035-3.txt is `W0R0 177 1 3 130891` (00, 01, 10, 11). Each other mode recorded zero stale observations across 655,360 slots. Several batches were strongly skewed. Treat the three observations as a witness, not a frequency estimate. Keep relaxed outcomes diagnostic and fail the paired release/acquire case on any 10.

### Integration review

The [project overview](../README.md) describes the verified x86 Linux lowering from MIR and the trusted source frontend. The [build guide](../rattle/README.md) distinguishes checking compiler proofs from verification of the final compiler executable. The [independent recheck guide](../rattle/bootstrap/recheck/README.md) restricts eligible programs to Claim {0, 0} without async, assembly functions or foreign functions. These assembly and pthread experiments cannot serve as such a proof.

Start integration with a pure scalar Rattle function for the 036 expression, specifying wrapping arithmetic explicitly. Compare the bit patterns of its MIR output and x86 execution with the recorded BigInt results before attempting vector lowering. Keep a record of source revision, exact MIR, executable digest and backend verdict. Independently recheck eligible claims in a clean checkout with KERNEL=both and record each result. The guide notes a sealing limitation in the proved kernel. Separate target semantics and preservation arguments remain necessary for ARM64 and RV64.

## Concurrent execution

[Run 50461740653](https://github.com/SmitVadodariya/rattle/actions/runs/50461740653) uses C11 atomics with a producer and consumer. Every batch starts after a reset barrier and ends before the next reset. Neither thread synchronizes between the two operations on an individual slot. The reader alternates its traversal direction across batches. Each mode covers 128 batches of 1,024 slots. Slots in one batch share a schedule and are not independent statistical trials.

W1 selects a release store to the flag. R1 selects an acquire load of the flag. Otherwise flag operations use relaxed ordering. Data accesses are always relaxed atomics. The four count columns use (flag,data) order 00, 01, 10, 11. Only 10 means the flag is set and the data is stale. The producer can update data between the two reads, so 01 is compatible with correct publication.

CI checks the total in every row, compares each observed pair with 034/orders.json, then injects one 10 into a synthetic W1R1 row while keeping the total fixed. The comparison must reject it. The model and observation checks only constrain individual pairs. They cannot prove the entire concurrent history valid. QEMU execution does not measure physical ARM64 or RV64 memory behaviour. No architecture-specific herd7 verdict is claimed.

Reproduce locally with `gcc -std=c11 -O2 -static -pthread universal/research/035-concurrent.c -o /tmp/mp035 && /tmp/mp035`. The [release](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50461740653-1) includes compiler versions, ELF files, focused disassembly and counts in 035. Use the workflow for the exact cross-compiler commands.

No stale observations occurred in any mode. In the native CI sample three modes produced only 11, so schedule diversity was limited. Local repeat runs produced mixed W1R1 results. No frequency or safety inference follows from a missing outcome.

## Message passing and stale data

A producer writes data (D) and publishes a flag (F). A consumer reads the flag (f) and data (d). Both words start at zero. The stores write one. The question is whether the consumer can observe (1,0).

| Required ordering | Candidate orders | Stale orders |
|---|---:|---:|
| Neither | 24 | 6 |
| Producer only | 12 | 1 |
| Consumer only | 12 | 1 |
| Both | 6 | 0 |

A stale result requires F before f and d before D. With both ordering constraints, D precedes F, F precedes f, f precedes d and d precedes D. That cycle rules out a total order. The script checks all 16 combinations of constraints and observed values using permutation enumeration and graph closure. Counts describe orders in this four-event abstraction, with no probability interpretation. Local negative controls independently removed each enumeration constraint and reversed each ordering edge in the graph checker. All four edits triggered assertion failures.

The assembly checks cover ARM64 STLR and LDAR and RV64 FENCE RW,W and FENCE R,RW. They inspect presence or absence of the ordering instructions in disassembly. They do not run concurrent threads or validate a complete architecture model. Next compare with architecture-specific herd7 tests and physical execution.

Run `node universal/research/034-message-passing.cjs` with both GNU cross-binutils packages. See [CI](https://github.com/SmitVadodariya/rattle/actions/runs/50461265318) and [evidence](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50461265318-1) for orders.json, assembly, objects and disassembly under 034.

References include the [Arm litmus primer](https://learn.arm.com/learning-paths/servers-and-cloud-computing/memory_consistency/litmus_syntax/) and [RVWMO specification](https://docs.riscv.org/reference/isa/v20240411/unpriv/rvwmo.html).

## Cross-target atomic checks

[Run 50460962795](https://github.com/SmitVadodariya/rattle/actions/runs/50460962795) compares 256 identical rows per target with an unsigned BigInt reference. Each row has eight little-endian 32-bit fields. The input fields are old value, comparison operand, replacement and increment. The remaining fields start as 0xa5 bytes. On output the first word holds the final value and the last four words hold the CAS return, fetch-add return, value immediately after CAS and unchanged guard. For example, starting at 0 with expected 0, replacement 0xffffffff and increment 1 should return 0 then 0xffffffff and finish at 0. Checking only the final value could miss an incorrect return.

The suite uses WASM i32 atomics, native Linux x86-64 locked operations, emulated ARM64 LSE and emulated RV64 LR/SC with AMOADD. RV64 uses a retry sequence for CAS. There are 128 matches and 128 mismatches, including boundary values and seeded inputs. This is single-threaded functional evidence. It cannot validate ordering under contention, prove progress, or establish Rattle compiler correctness.

Run `node universal/research/033-cross-atomics.cjs` on Linux x86-64 with the cross-tools below. Check for four pass lines. Local runs may skip absent assemblers. CI requires all targets. [Release evidence](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50460962795-1) under 033 includes input, expected bytes, assembly, executable modules and output buffers.

Local negative controls each produced a mismatch. To reproduce, separately replace the x86 CAS result register with %edx at offset 16, replace xaddl with addl, redirect the store at offset 20 to 28, or load the comparison from offset 0 instead of 4.

## Reproduction
Run from repository root with Node and Python 3. On Linux install qemu-user and binutils-aarch64-linux-gnu and binutils-riscv64-linux-gnu. See the independent-abi workflow for exact commands. Generated ELF/WASM fixtures are reconstructed by scripts; historical binary bytes are not all archived.

## Preservation contract
For every experiment commit source, deterministic input generator or input files, expected results, actual output, tool versions, tested commit, exit status, limitations, and SHA-256 for retained binaries. Preserve failures and counterexamples. Store small sanitized logs under universal/evidence; use versioned release assets for large binaries with checksums and source commit. Never publish secrets or private data. Keep formal theorem statements, proof source and independent checker verdicts distinct from tests. Do not label a fixture as a compiler proof. The workflow publishes tagged prereleases for research script and workflow pushes on this branch. Each release contains evidence.tar.gz and its SHA-256. The publishing job downloads both assets, checks the original digest against the downloaded digest, checks the extracted files against SHA256SUMS and confirms the source commit. Inspect the test job and manifest separately. A failed test may also have a successfully archived release.

## Review on 19 December 2026

- [030](https://github.com/SmitVadodariya/rattle/actions/runs/50459451176) exercised one WASM instance with 252 value cases and eight traps. That run did not race workers.
- 029 previously counted two preliminary reads without testing their values. The revised model checks observations and compares the same six schedules with a split check and store. In four schedules both workers read zero. Only the split version lets both claim success. The CAS always compares against zero.
- 031 synchronizes four Node workers before every race. Each attempts to claim a fresh word and then requests 16 tickets. Worker scheduling can vary. The test does not require simultaneous execution or a particular winner distribution.
- 032 independently reconstructs the winner from the zero return. Each round must contain exactly the next 64 tickets because the next barrier cannot open until every worker finishes its batch. A global count alone misses exchanges between rounds. Negative controls cover worker order, a cross-round swap and two winners.
- 027 and 028 are bounded models. The original 028 test only read the opposite address. Its additional case now buffers x=1, y=7, x=2. The writer immediately sees (2,7) while the peer sees (0,0), (1,0), (1,7), then (2,7) as stores drain. To reproduce three local negative controls in separate copies of read(), replace findLast with find, read memory unconditionally, or always use buffer zero. Each copy should fail an assertion.
- [Stage-one trial](https://github.com/SmitVadodariya/rattle/actions/runs/50453114171/job/155675560949) passed stage zero. The one-worker trial started at 06:27:22 UTC, logged “MIR: 2679 batches” at 07:09:59 and returned 124 at 07:27:22 under a 60-minute timeout. This does not establish a compiler defect or successful bootstrap. Suggested follow-up for Thor is to keep the same inputs and worker count, log elapsed time and peak memory by phase, and allow a longer run.

## Evidence locations

[Verified release for the full test suite](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50460197527-1) includes 14 ELF programs, a WASM module and its worker trace. [Run log](https://github.com/SmitVadodariya/rattle/actions/runs/50460197527).

[Recovery release](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50460309453-1) contains fresh evidence and original Actions ZIPs for 50459948888, 50460134768 and 50460171583. Their test jobs succeeded but their publication jobs returned HTTP 403. Each ZIP has its own manifest. Use the inner manifest for the original commit, not the outer release tag. No claim is made about the cause of those responses.

For future recovery while artifacts are available, use one line per ZIP in the commit message of a workflow-triggering push. Use the format `Recover-evidence: ARTIFACT_ID SHA256` with a numeric ID and 64 lowercase hexadecimal digits from the original upload log. The publisher checks the source branch and artifact name, verifies the raw ZIP before inclusion, and checks the downloaded archive again. Wait for publication before changing the workflow.

## Offline replay

Use the source commit in manifest.txt. From the matching repository root, with the two release assets in an empty directory named replay, run

```sh
(cd replay && sha256sum -c evidence.tar.gz.sha256 && tar -xzf evidence.tar.gz && sha256sum -c SHA256SUMS)
sha256sum -c replay/source-sha256.txt
python3 universal/research/032-replay.py replay/031-results.json
```

The new archive covers the 031 WASM module and observations, 019 and 024 assembly and ELF files, 024 input data, and both emulator suites' expected and actual bytes on successful execution. Checksums detect changes relative to the recorded digests. The replay checks trace consistency and does not independently establish which binary ran.

## Outstanding
Historical logs and transient binaries not comprehensively recovered; full bootstrap, dual-kernel recheck, weak-memory validation on physical hardware, vector extensions and machine-checked backend refinement remain open. No claim of full archive completeness.
