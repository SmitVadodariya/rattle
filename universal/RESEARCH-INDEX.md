# Rattle Universal research archive

Inventory against upstream baseline 3237c1496bb7566637d2bacf51c67d8c984d4e56. Independent research branch only; Thor's baseline and stage-one branches remain separate.

## Independent status through 096 · 20 December 2026

**Prepared a [local VM runner](standalone/vm/README.md) for the dual-kernel recheck.** The [offline tests and host measurements](evidence/096-preflight.txt) show five passing driver tests and a blocked local run. This session has about 9 GiB available, no swap and under 18 GiB free disk. The upstream estimate for the final step is about 41 GB. The VM can reuse the accepted Stage 5 ZIP or bootstrap from pinned source. The ordered verdict caches, listing and MIR must still be built. **compiler_satisfies_claim remains NOT_TESTED.**

## Independent status through 095 · 20 December 2026

**110 generated native cases and 77 exact rejection diagnostics passed.** [095 results](evidence/095-generated.txt) expand 112 program declarations and 77 error declarations from the selected packages. Two assuming variants require separate foreign-code and proof configuration. The 094 replay matched its prior output exactly. These additions bring the Linux execution count to 1,129 across native, interpreter and optimized configurations, plus 363 diagnostic checks. Separate configurations may use the same source.

## Independent status through 094 · 20 December 2026

**[73 additional native programs passed](evidence/094-extra.txt).** Revisited all 84 direct exclusions in 090. The combined total is 565 distinct native cases out of 576 direct program_test declarations in the selected folders. Seven require loopback networking and four request a processor-specific path that unproved linking cannot certify. No socket policy was relaxed. The 404 interpreter and 50 optimized tests are additional executions of overlapping cases. The 286 negative compiler tests are separate. [Reproduction](standalone/README.md).

## Independent status through 093 · 20 December 2026

**The final compiler matched all 286 expected diagnostics and passed 50 optimized runs.** [091](evidence/091-proof.txt) reproduced the scalar theorem and typing digests under Stage 5 with both negative controls. [092](evidence/092-errors.txt) covered every .rt and .rs case under tests/errors. [093](evidence/093-optimized.txt) exercised the 50 programs from 090 that opt into optimization. Every exit status and stdout matched its baseline record. This brings the independent execution total for 090–093 to 946 runs, plus 286 rejection cases. The [scalar result](fixtures/scalar/CONTRACT.md) leaves independent two-kernel verification open.

## Independent status through 090 · 20 December 2026

**Stage 5 passed 492 native and 404 interpreted tests.** The [engineering handbook](https://github.com/SmitVadodariya/rattle/blob/f9dccc9fea18a6bfeba0d7b9681e2ab283d3edf1/universal/ENGINEERING-HANDBOOK.md) records the completed bootstrap and identifies independent regressions as open. [089](evidence/089-stage5.txt) checked both final ZIPs, compiler and runtime identity, 209 links and the 837-entry inventory. Stage 5 reproduced all 28 earlier baseline library products. This verifies the retained receipts and a fresh subset of products. The full fixed-point comparison was performed by the upstream jobs.

| Direct upstream cases | [Native](evidence/090-native.txt) | [MIR](evidence/090-mir.txt) |
| --- | ---: | ---: |
| Library | 250 | 180 |
| Language | 124 | 123 |
| Programs | 65 | 52 |
| First programs | 26 | 26 |
| Arrays | 15 | 12 |
| Dialect | 12 | 11 |

Every shared case matched its expected status and exact output in both modes. [Initial failures](evidence/090-initial.txt) came from omitting the default scratch-directory argument. The corrected native runner passed all ten. [Scope and reproduction](standalone/README.md) list exclusions.

## Independent status through 088 · 20 December 2026

**[Stage 3 MIR interpretation](evidence/088-interpreted.txt) passed all 38 eligible array and first-program cases.** Each result matched its upstream outcome and exact stdout. Checked the 38 shared status and output records against both native sets in 086–087. The pinned array tests large, patterns and rows explicitly disable interpretation. All three passed the four native builds.

**Stage 4 update at 13:39 IST.** [Run 50600051245](https://github.com/SmitVadodariya/rattle/actions/runs/50600051245) started at 13:38 IST. The first job was generating bodies and interfaces for items 1–69. The [workflow at the run revision](https://github.com/SmitVadodariya/rattle/blob/4e827ea605b899e395b3c0defc0ac006dd9f0398/.github/workflows/universal-stage-four-bodies.yml) places 70–139 and 140–208 in dependent jobs. A completed body checkpoint alone does not establish a linked compiler or fixed point. This observation supersedes the earlier idle snapshot.

## Independent status through 087 · 20 December 2026

**164 native runs passed.** All 15 array cases and 26 first programs matched the pinned upstream exit statuses and stdout. [086](evidence/086-programs.txt) compares three baseline compilers using the same library files. Each case produced identical objects and executables across stages. [087](evidence/087-whole.txt) compiled each program and all seven libraries together with Stage 3 O3 and fallback disabled. Six programs intentionally panic. The runners checked for a panic diagnostic and status 132. [Replay guide](standalone/README.md).

## Independent status through 085 · 20 December 2026

**[All 15 entry-point runs passed](evidence/085-main.txt).** Stages 1, 2 and 3 each compiled the five upstream tests/main cases. Unit and success exited 0, alias exited 7, never aborted with status 132 and failure exited 1 with the expected error. Objects, executables and streams matched across compilers for each case. [Replay guide](standalone/README.md).

**Bootstrap status at 13:26 IST.** [Stage 4 core](https://github.com/SmitVadodariya/rattle/actions/runs/50596302678) succeeded. Only the older Stage 3 run 50557296684 appeared queued. No active Stage 4 build appeared. The full Stage 4 compiler, Stage 5 fixed point and remaining suites stay with the bootstrap owner. See [remaining work](#remaining-work-in-dependency-order) for host and proof requirements.

## Independent status through 084 · 20 December 2026

**[Balanced native tests passed](evidence/084-balanced.txt).** The Stage 2 and Stage 3 dev programs and Stage 3 O3 with fallback disabled each matched all 65,536 pairs from 073. Both Wasm modules also matched. Removing the final byte produced the expected unexpected-end-of-file panic on all three native builds. [Driver and replay](standalone/check_balanced.py).

## Independent status through 083 · 20 December 2026

**Fresh Stage 1 and Stage 3 baseline builds matched.** [Both sets](evidence/083-fresh.txt) started with empty output directories. Each produced 28 library files, the scalar MIR, object and linked executable. All 31 products plus stdout were byte-identical. The [manifest](evidence/083-sha256.txt) includes the three compiler binaries and checked scalar artifacts. This comparison concerns a single program and its libraries. The bootstrap fixed point remains a separate test.

## Independent status through 082 · 20 December 2026

**[Expanded audit](evidence/082-audit.txt) finished with target omissions.** Investigated a GCC -O3 abort and reproduced exhaustion of the historical relay's spin limit. The local [elapsed-time variant](standalone/relay_wait.py) detected both an unreachable flag and incorrect payloads. Normal builds passed 200,000 rounds in total. The rerun covered 53 script invocations including three partial scripts with 12 explicit skips. Fresh 019 and 024 also need cross tools.

## Independent status through 081 · 20 December 2026

**Stage 3 checked the [scalar contract](fixtures/scalar/CONTRACT.md).** The [explicit proof](fixtures/scalarcheck/proofs/Lib.antt) discharged the generated return goal and typing passed. [Replay and negative controls](evidence/081-obligations.txt) confirm the automatic tactic alone left the goal open and the wrong multiplier failed. This result assumes core contracts. It excludes the IO harness, executable correctness and independent kernel replay.

## Independent status through 080 · 20 December 2026

**Standard-library scalar fixture passed.** [Six executions](evidence/080-compiler.txt) gave identical 704,099-byte streams across Stages 1 and 3 baseline, Stage 3 MIR interpretation, Stages 2 and 3 dev and Stage 3 O3 with fallback disabled. Each passed three comparators over 65,585 rows. The baseline comparison matched 21 library files plus the scalar MIR, object and ELF. The two dev executables were identical. [Replay instructions](standalone/README.md) cover the saved Stage 1 products. Linking used `--unproved`.

Stage 3 also regenerated all four [Stage 4 core](https://github.com/SmitVadodariya/rattle/actions/runs/50596302678) products byte for byte. This checks the first crate only.

## Independent status through 079 · 20 December 2026

**Stages 1–3 confirmed.** The [job excerpts and local results](evidence/079-results.txt) record the successful recoveries. The [receipt](evidence/079-bootstrap.json) pins source revisions, job IDs, artifact IDs, byte counts and SHA-256 values.

| Gate | Result |
| --- | --- |
| [Stage 1](https://github.com/SmitVadodariya/rattle/actions/runs/50493443067) | Backend succeeded. Recovered the exact binary from the Stage 2 input archive on run 50542433075. That later run itself failed. |
| [Stage 2](https://github.com/SmitVadodariya/rattle/actions/runs/50552739740) | Link recovery passed. Both the executable and its AnTT image match the inputs to the Stage 3 recovery. |
| [Stage 3](https://github.com/SmitVadodariya/rattle/actions/runs/50592992215) | Recovered dev compiler passed. [Functional acceptance](https://github.com/SmitVadodariya/rattle/actions/runs/50596048198) used the accepted ZIP. Locally reran the saved alias and unit executables in isolation with exits 7 and 0 and empty output. |
| [Stage 4 core](https://github.com/SmitVadodariya/rattle/actions/runs/50596302678) | Passed for one crate. Four products verified. No full Stage 4 compiler or Stage 5 fixed point established here. |

Run `python3 -B universal/standalone/check_bootstrap.py ARCHIVES` with the first six ZIPs named by ID in the receipt. The [verifier](standalone/check_bootstrap.py) reads bytes without executing binaries. The seventh ZIP supplies source for subsequent local experiments. Only the older Stage 3 run 50557296684 appeared queued at 13:08 IST. It was left untouched.

## Independent status through 078 · 19 December 2026

**Original reports reconciled.** The [Stage 1 snapshot](evidence/078-stage-one.md) records a successful frontend, the saved 2,679 MIR files and the backend handoff. The combined backend step remained in progress at 22:51 IST. The trial belongs to the bootstrap branch.

The original [RV64 loop](research/017-cross-loop.md), [independent review](research/023-review.md), [array sums](research/026-evidence.md), [export and layout](evidence/048-049-windows-layout.md), [relay](evidence/050-windows-relay.md), [scalar comparison](evidence/051-057.md) and [058, 059 and 061 sections](standalone/README.md) now link the later corrections to their historical evidence. The original vector, atomic, concurrency and mutation sections in this index also carry the review findings. The raw receipts remain unchanged.

[Latest expanded audit](evidence/077-audit.txt) · [Reproduction instructions](standalone/README.md) · [Remaining dependencies](#remaining-work-in-dependency-order)

## Independent status through 077 · 19 December 2026

**All 1,000 mutation cases classified for the 009 program generator.** The [checker](standalone/check_equivalence.cjs) reproduced the original corpus digest. [Method and example](standalone/README.md#077--which-mutations-change-final-output) · [All IDs, inputs and outputs](evidence/077-witnesses.json) · [Audit output and versions](evidence/077-audit.txt)

| Final result | Cases | Evidence |
| --- | ---: | --- |
| Different | 694 | An input pair distinguishes the complete functions in each case. Wasm execution and the BigInt interpreter agree on both outputs. |
| Same from the first operation | 52 | The same local is used twice for AND and OR. |
| Same after later operations | 254 | The first operation has a distinguishing input. A conservative bit analysis eliminates every possible differing output bit in each of 1,024 shift-count classes. These IDs match the unresolved set from 070. |

The earlier 948 figure describes changes observable **at the first operation or at the end**. It includes the 254 cases where the difference disappears. The new analysis checked its bounds against 65,536,000 concrete comparisons with no missed difference. This result applies to the 1,000 specified substitutions in straight-line i32 programs. It is separate from formal kernel checks.

**Replay status.** Both runs exited 0 after adding 077. The expanded audit ran 53 top-level scripts, including 3 partial runs with 12 target skips. Two other emulation scripts still need cross-tools. The [guide](standalone/README.md) covers strict checking, optional archives and GCC tests. Fresh native RV64, sustained Windows measurements and compiler-dependent work remain open. The concurrent Stage 1 trial and workflow definitions were left alone.

## Independent status through 076 · 19 December 2026

**Combined review of the independent research tree.** [Run the audit](standalone/README.md) · [Recorded results](evidence/076-audit.txt) · [Research source through 075](https://github.com/SmitVadodariya/rattle/commit/c7704e732cd273d89038099adb805491154d08cd)

Both the local-only and expanded audits exited 0. The expanded audit ran 52 top-level script invocations. It included all 31 numbered Node fixtures, a fresh 031 trace checked with 032, the 063–068 replay with original archives and logs, and the 070–075 regressions. The checksum list now covers every tracked research file except the list itself, plus the referenced inputs outside this directory.

| What ran | Outcome |
| --- | --- |
| Fresh x86-64 C tests at -O0 and -O3 with UBSan | All eight 035 rows had 131,072 observations apiece. No stale release/acquire observation. Two relay runs had zero stale reads in 200,000 rounds combined. This is finite sampling. |
| Fresh local AArch64 and RV64 work | Missing cross-binutils and QEMU prevented 019 and 024. Three partial scripts reported 12 more omissions. The strict option exited 1 as expected. |
| Saved target evidence | 18 ABI and native pairs, two arithmetic ZIPs and four job logs passed their checks. The 046 compatibility output passed three comparators. |
| Measurements | Median ratios on this host were 5.12× for 010, 3.76× for 059 verification and 1.27× for synthetic Linux snapshot preparation. |

The independent branch still needs physical RV64 execution and a sustained Windows project workload. The original fixture, generated obligations and compiler-stage validation depend on the bootstrap work. Neither a native target result nor a compiler proof is inferred from model or transcript checks.

## Independent status through 075 · 19 December 2026

**Windows snapshot preparation.** On Linux a tracked directory link to a directory with only local files silently disappeared from the ZIP. The [exporter](windows/export.py) now stops if a directory link has no tracked descendants. This is a reproduced fixture bug. There is no evidence of a missing file in the archived Windows runs.

The exporter sorts tracked paths once and uses binary search to locate each directory prefix. The [048 regression](research/048-export-test.py) covers nested links, neighboring prefixes, renamed files and rejection of empty or untracked-only targets, alongside the original manifest checks.

[Six alternating pairs of Linux builds](evidence/075-export.json) measured 324 ms before and 256 ms after, a median ratio of 1.27×. The synthetic repository contained 3,205 tracked paths and 128 directory links. Each of the 12 builds produced the same manifest and all 4,101 member hashes matched. The timing includes Git and ZIP creation. A full repository export and a Windows workload remain unmeasured in this review.

~~~sh
python3 -B universal/research/048-export-test.py
old=$(mktemp)
git show aad8f7d2811cc7c840ebdab45689b2a8aa23c006:universal/windows/export.py > "$old"
python3 -B universal/standalone/bench_export.py "$old"
~~~

## Independent status through 074 · 19 December 2026

**Division verification took 337 ms at the median, down from 1,269 ms.** Six pairs of separate Python 3.12.16 processes ran in alternating order on Linux x86-64, including startup and ZIP checks. The [measured 3.76× ratio](evidence/074-verify.json) applies to this offline evidence verifier.

The [verifier](standalone/verify.py) still checks all 343,680 records across the five streams against integer identities. It now pins the input order, decodes signed words without creating a function for each row and tests the same 32 altered records directly. Previously each alteration copied the entire output and rechecked every earlier group. Additional tests rejected a fault in the final group through the full stream path, truncation, a missing record, an invalid flag and an oversized result. The 073 corpus also passed the revised identities.

Reproduce the [benchmark](standalone/bench_verify.py) using the 059 ZIP described in the [replay guide](standalone/README.md).

~~~sh
old=$(mktemp)
git show 85a21f538390ba363b9543ee6117fcd4b4038843:universal/standalone/verify.py > "$old"
python3 -B universal/standalone/bench_verify.py "$old" ARCHIVES/17317997442.zip
~~~

## Independent status through 073 · 19 December 2026

**Input coverage gap found and supplemented.** With an odd multiplier and odd increment the generator flips parity on every step. Taking successive values in pairs repeatedly selected just one parity combination. This affected the generated samples. Fixed edge tables contributed other pairs. The original corpora and receipts are unchanged.

| Suite | Previous generated inputs | New independent check |
| --- | --- | --- |
| 056 scalar and 036 SIMD | 65,536 even/odd scalar pairs, 1,711 odd/even vector lanes | Both executed every low-byte pair once with new upper bits. All 65,536 results per module matched `a*b + b*b` modulo 2³². |
| 033 atomics | Two of 16 combinations of old parity, compare success, desired parity and delta parity | All 16 combinations ran 128 times each. Failed comparisons covered every single-bit difference. All 2,048 records including guards matched. |
| 059 division and remainder | 65,536 even/odd generated pairs across 32 flag groups | Each group ran every pair of low five bits twice plus 100 boundaries. Narrow cases include nonzero upper words. All 68,736 rows matched Python identities, the pinned Wasm and a fresh x86-64 GCC build with undefined-behavior checks. Three malformed C streams were rejected. |

[084](evidence/084-balanced.txt) extended the same scalar input bytes to three native Rattle builds with a stdin driver. All three matched the decimal reference. The original 073 Wasm receipts remain unchanged.

[Reproduction and checks](standalone/check_coverage.py) · [Wasm runner](standalone/coverage.cjs) · [Two archived modules](evidence/073-images.json) · [Commands and digests](evidence/073-coverage.txt)

Run `python3 -B universal/standalone/check_coverage.py`. Add `--gcc` on a little-endian host with GCC and UBSan. Add `--archives ARCHIVES` to compare the two newly recorded Wasm modules with all 18 ABI ZIPs. Both options passed here. These are fresh arithmetic and single-thread atomic checks. They do not measure target throughput, memory ordering or compiler output.

## Independent status through 072 · 19 December 2026

**Cross-target evidence reviewed.** The [offline checker](standalone/check_targets.py) verified all 18 ABI ZIPs paired with native runs in [066](evidence/066-abi.json). [Recorded output](evidence/072-targets.txt) includes both the full pass and the single-archive recovery test.

- Rebuilt 019 and 024 sums, 033 atomic results and 036 vector rows. All 774 binary members matched, including inputs, reference results, returned words, padding and untouched tails. These are 43 comparisons per saved run with repeated inputs.
- Replayed 18 worker traces with 032, reconstructed 034 ordering witnesses and checked instruction words and offsets in 144 disassembly listings. Checked 54 archived 035 counter reports. Each had the expected totals and zero stale release/acquire observations. These counters are separate from the native ARM trials in 066.
- All 13 available 043 Rust output streams matched the expanded scalar expression byte for byte. Eight altered members and three damaged traces were rejected in memory after ZIP verification.

Run `python3 -B universal/standalone/check_targets.py ARCHIVES` with the 18 ABI ZIPs named by artifact ID. For a durable sample extract `research-evidence-50477306319-1.zip` from the [combined release](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50477820745-1), save it as `ARCHIVES/17305826776.zip` and add `--single`. This checks archived results for the cross tools skipped by 069. Fresh QEMU and hardware runs remain separate.

## Independent status through 071 · 19 December 2026

**Three verification problems reproduced and fixed.** [Tested commands, versions and output](evidence/071-validation.txt) · [Comparison with 070](https://github.com/SmitVadodariya/rattle/commit/d781207f21c662678a4f57adc69de64f36555894)

| Check | Previously accepted | New result |
| --- | --- | --- |
| [014 RV64I model](research/014-rv64i.cjs) | 1048723.5, 4296016019 and −4293918573 all executed as ADDI x1,x0,1 after JavaScript coercion. An invalid step budget could disable the loop bound. | Rejects invalid words, PCs and budgets before mutation. 13 new cases and the 015 and 017 integrations passed. |
| [049 layout model](research/049-layout.py) | A missing source or a run outside the checkout could bypass the source pin. The earlier CI job separately required the source. | Resolves the source relative to the script. The [regression](standalone/check_layout.py) confirmed 1,167,184 comparisons and rejected missing and changed inputs even with a correct file in the working directory. |
| [058 platform receipts](standalone/platform.py) | Removing the Windows export line, changing a full suite to a filtered run, inserting an extra failed verdict or giving impossible process peaks could still pass the earlier validator. | Validates the run, job IDs, snapshot revision, suite names, counts, filters, verdicts, initial counters and peak order. All 12 controls failed as expected. The saved 12 allocation cycles and 75 selected log lines still passed. |

These fixes affect the research checks. The original results remain valid under the stronger checks. The next review covers the archived cross-target outputs and division coverage. No running work was changed.

## Independent status through 070 · 19 December 2026

**Mutation replay and coverage.** [010](research/010-wasm-mutation.cjs) now imports the [009](research/009-wasm-differential.cjs) generator and interpreter directly. The former implementation extracted JavaScript by splitting a source file on the spelling of a loop and evaluating the result. Removing that step and reusing the compiled prefix inputs kept all 64,000 random and 392,000 extra checks. The original and revised ordered program, mutant and random-input transcripts matched SHA-256 ff6b1eb12899e151cfe0eb7749e2da98682b53e19f8ce36b7cfe38ae76e998c9. The independent [011 replay](research/011-wasm-survivors.cjs) remains unchanged.

| Test | Original median | Revised median |
| --- | ---: | ---: |
| 009 | 351 ms | 316 ms |
| 010 | 3,999 ms | 781 ms |

[Six alternating pairs](evidence/070-timing.json), separate Node 24.24.0 processes on Linux x86-64. The 5.12× ratio for 010 describes the fixture on this host. No compiler timing inference follows.

**Correction to the earlier 948 figure.** Of 1,000 mutations, 657 changed final output on the seeded inputs and one more did so on boundary inputs. Another 290 changed the intermediate prefix only on that corpus. The remaining 52 replace x AND x with x OR x. Both operations give x. [Additional probes](standalone/check_mutations.cjs) tried up to 7,680 extra pairs per prefix-only program. They found [36 new full-output witnesses](evidence/070-mutations.json), taking the total to **694**. Program 4 on (1298072198, 217912353) changed from 1678781374 to 3757059006. The 254 without a final-output witness remain unresolved.

Run these from the repository root. The benchmark reads the two original scripts from a temporary directory. It executes those reviewed scripts and the current versions.

~~~sh
node universal/standalone/check_mutations.cjs
old=$(mktemp -d)
for f in 009-wasm-differential.cjs 010-wasm-mutation.cjs
do
  git show a49143fd8d97bafd84364fd7ad3bc407c101c916:universal/research/$f > "$old/$f"
done
python3 universal/standalone/bench_mutations.py "$old"
~~~

All checks exited 0. The next fixes concern invalid RV64 model inputs, missing layout source and incomplete platform evidence.

## Independent status through 069 · 19 December 2026

**First audit checkpoint.** All 118 files in the [068 research tree](https://github.com/SmitVadodariya/rattle/tree/a49143fd8d97bafd84364fd7ad3bc407c101c916/universal) matched Git. The [baseline log](evidence/069-baseline.json) records 54 local commands, including all 31 numbered Node fixtures. Every command exited 0. Three fixtures printed 12 skips across the AArch64 and RV64 paths in 033, 034 and 036. The local host lacks cross-binutils and QEMU. Test and proof receipts remain historical evidence.

Replay each command array at the recorded revision from the repository root, with ARCHIVES pointing to the original ZIPs by artifact ID. The 046 ABI ZIP is inside the [combined recovery release](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50477820745-1). The [standalone guide](standalone/README.md) lists the other two. Only temporary directory and synthetic Git commit names were normalized. These are one-pass timings including startup, with no comparison to a production compiler.

**Next investigations.** 010 took 3.503 s versus 0.718 s for 011. The first uses dynamic evaluation. Their totals count 658 full-output detections and 948 when prefix observations are included. Check the detection boundary and measure the effect of removing duplicate work. Review the missing-source path in 049 and the replay checks for hidden evidence gaps. Stage 1 remains separate.

## Independent status through 068 · 19 December 2026

**063–068 passed locally.** [Replay and limits](standalone/README.md) · [Tested source](https://github.com/SmitVadodariya/rattle/commit/038ba25c10c4895a07d70b8429b13f5dd4c83472) · [Commands and output](evidence/063-068.txt) · [Current checksums](standalone/checkpoint.sha256)

| Milestone | Completed work |
| --- | --- |
| [063](standalone/README.md#063) | Corrected the ARM method in the [017 report](research/017-cross-loop.md) and reproduced all 3,084 runs. |
| [064](standalone/README.md#064) | Checked the scalar loop instructions in both 056 ELFs and the Wasm expression. All 22 mutations failed. Wasm matched 65,585 rows. |
| [065](standalone/README.md#065) | Guarded Wasm matched 68,736 division and remainder records. Raw operators trapped 328 times. Strict MIN remainder −1 needs a quotient guard. |
| [066](standalone/README.md#066) | Reconciled 46 ABI runs and 35 release records. Checked 36 original ZIPs and 90 ARM trials. Kept two quarantines and one failure. |
| [067](standalone/README.md#067) | Matched 75 lines across four original platform and kernel logs. Preserved the first link failure. |
| [068](standalone/README.md#068) | Verified 46,337 Wasm memory copies, 192 traps without partial writes and five rejected mutants. |

The full local replay and offline replay both exited 0. The checkpoint updates only this research branch. No workflow was edited or dispatched. Thor retains the separate Stage 1 run. The next independent hardware checks require native RV64 and a Windows project workload. The compiler, exact standard-library output and general refinement gates below remain open.

## Independent work after 057 · 19 December 2026

[Results, replay commands and limits](standalone/README.md) · [Permanent 059–061 evidence](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50508657209-1)

| Milestone | Verified outcome |
| --- | --- |
| 058 | 55 Windows and 56 Linux integration tests, plus 12 measured Windows allocation cycles |
| 059 | 68,736 division and remainder records per target across x86-64, WebAssembly, AArch64 and RV64 |
| 060 | Byte provenance, initialization, overlap and bounds checks with six deliberately broken implementations |
| 061 | Independent arithmetic replay, restored source file and audit of 34 prior releases |
| 062 | Three fresh kernel pairs agreed on all nine comparisons. The overflow guard refused the deliberately misconfigured build. |

## Results through 057 · 19 December 2026

See [051–057 results, limitations and replay commands](evidence/051-057.md). Earlier status entries below are historical.

| Work | Checked result |
| --- | --- |
| [048–049](evidence/048-049-windows-layout.md) and [050](evidence/050-windows-relay.md) | Windows export, layout sampling, initial allocator tests and native C relay |
| [051](evidence/relay/verify.py) | 72 herd7 queries across three models. Two initial disagreements preserved and explained |
| [052](tools/audit-releases.py) | 31 releases reviewed in the final audit, including one historical failure and one quarantine |
| [053](evidence/053-platform.json) | Both library suites passed on Windows and Linux, 36 and 33 tests respectively |
| [054](proofs/scalar/src/Lib.antt) | 21 checked statements including eight new vector layout bounds |
| [055](rv64/replay.py) | Original RV64 ELFs passed under QEMU, four vector lengths and five concurrent trials |
| [056](scalar-targets/scalar.cjs) | 65,585 cases on three targets. Identical AArch64 ELF rechecked on native ARM |
| [057](fixtures/scalar/CONTRACT.md) | Wrapping arithmetic and lane formulas traced to pinned core sources |

## Earlier verification through 047

The [verification records](evidence/verified-models/README.md) include the three original ZIPs from the two dual-kernel runs and the memory-model run. They are stored directly in Git. GitHub readback matched the original artifact digests. The pinned ZIPs are sufficient for checking the reports offline. Rebuilding the proofs and models uses the source commits in their [inventory](evidence/verified-models/inventory.json).

- [Extended AnTT run](https://github.com/SmitVadodariya/rattle/actions/runs/50477345094) admitted 13 declarations, zero holes and zero rejections. Both kernels checked each [displayed statement](proofs/scalar/src/Lib.antt) with no axioms reported and the native nat extension enabled. The arithmetic result includes the wrapping 64-bit intermediate used by the reference probe. The seven vector lemmas cover progress, count conservation, byte stride, active-lane bounds, termination at the endpoint, the balanced suffix and the gap created by an incorrect fixed stride. They are local facts over naturals subject to explicit premises.
- [Memory-model check](https://github.com/SmitVadodariya/rattle/actions/runs/50477072557) closed the four-event question from 034. On both AArch64 and RISC-V the reader can observe a published flag with stale data if either ordering edge is omitted. All eight sets of final states matched. This is a result for the two model files from herdtools7 7.58. General concurrent histories and a proof of Rattle's ordering semantics remain open.
- [046](https://github.com/SmitVadodariya/rattle/actions/runs/50477306319) passed ABI and native ARM64. Publication returned HTTP 403. The original logs and ZIPs distinguish the publication failure from the successful tests. Verified 137 member digests, 50 source files, the full 704,099-byte Rust output, both deterministic ARM64 outputs and all five ARM64 trials. The strict comparator rejected all 15 mutations.
- The [native ARM ZIP](evidence/native-arm-50477306319-1.zip) came from artifact 17305945718. The original ABI ZIP came from artifact 17305826776. [Recovery run](https://github.com/SmitVadodariya/rattle/actions/runs/50477628245) checked the ABI ZIP against its recorded digest, published the [replacement release](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50477628245-1) and verified it again after download. The [combined release](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50477820745-1) also includes the native ARM and first proof ZIPs. Extract research-evidence-50477306319-1.zip from evidence.tar.gz.

To check the recovered pair from the repository root, use:

```sh
python3 universal/tools/verify-recovered-046.py /path/to/research-evidence-50477306319-1.zip universal/evidence/native-arm-50477306319-1.zip
python3 universal/evidence/verified-models/verify.py
python3 universal/evidence/verified-models/test_verify.py
```

### Remaining work in dependency order

1. [Original Stage 1](https://github.com/SmitVadodariya/rattle/actions/runs/50461026539) reached its 330-minute limit after writing 2,679 MIR batches. Exit 124 produced no verified compiler. The [checkpoint retry](https://github.com/SmitVadodariya/rattle/actions/runs/50493443067) completed the frontend with 76 crates and 2,679 MIR files. The [078 status record](evidence/078-stage-one.md) confirms the upload metadata and backend handoff. [079](evidence/079-results.txt) subsequently confirmed successful backend completion, executable identity and the CLI smoke test.
2. Stage 2 recovery and Stage 3 dev acceptance passed. Stage 4 and Stage 5 reached the fixed point recorded in 089. Remaining work includes the 11 direct exclusions listed in 094, generated and other test families and an independent two-kernel recheck. [085](evidence/085-main.txt) covers all five native baseline programs in tests/main on Stages 1–3. Checkpoints 086–087 add the arrays and first_programs native suites. [081](evidence/081-obligations.txt) passed the generated scalar return proof and typing. [080](evidence/080-compiler.txt) completed the original standard-library-linked fixture on x86-64. The [reduced IO result](https://github.com/SmitVadodariya/rattle/actions/runs/50484079743) used a test shim. The [scoped bootstrap theorem](https://github.com/SmitVadodariya/rattle/actions/runs/50477866876) did not check a specific program.
3. Fresh 019, 024 and the skipped parts of 033, 034 and 036 require AArch64 and RISC-V cross-binutils and user-mode QEMU. Native RV64 execution still requires a suitable Linux host with atomic and vector support. Windows commit pressure has been measured for retained sessions. Large-project compiler workloads and prolonged growth still need separate measurement. Full WASM, ARM64 and RV64 compiler integration and refinement still require source-to-MIR, memory, traps, ordering and instruction-level arguments.
4. Retain the failed runs and quarantine. Missing original chat turns, transient logs and the initial reference executable cannot be recovered from hashes alone.

## 044 Exact receipt and row checks

[Run 50476448770](https://github.com/SmitVadodariya/rattle/actions/runs/50476448770) · [Release](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50476448770-1) · [Test](evidence/044-check.cjs) · [Recovered core-only source](evidence/043-reference-main.rt)

The regenerated probe matches the SHA-256 in the original reference log. The first JSON receipt passed the weighted sum through a JavaScript Number and serialized 4612318480436922000. The raw log and a fresh integer calculation both give **4612318480436922393**. The corrected receipt stores this u64 as a decimal string. Read it with BigInt. The original compiler input already used the exact value.

Two sums alone cannot validate the output stream. For rows 2 through 4, changing (1,4,1) to (2,2,2) leaves the sum at 6 and the weighted sum at 18. The deltas are (1,−2,1), whose sum and weighted sum vanish at any three consecutive positions. Test 044 verifies this on the complete stream. Both the digest and the row comparator reject the altered stream. The core-only probe additionally compares each result with a widened expression. This example tests an aggregate-only validation strategy.

After unpacking the source bundle, run `node universal/evidence/044-check.cjs /path/to/043/rust.stdout` from its root. The archived stdout uses rustc with the dialect line removed. A full Rattle stdout comparison still needs a suitable compiler build.

[Selected job output](evidence/044-audit.txt) records 25 prior tags. Of these, 23 recorded successful runs, one captured an audit failure and one is quarantined. The current release passed download verification with 146 member checks and one archive check. On Neoverse-V3 the fourth ARM64 trial recorded W1R0 counts 131053, 5, 2, 12. Paired W1R1 recorded no stale values across five trials. Schedules were skewed and the counts cannot establish a frequency or a proof.

## Milestones 038–043

| Work | Evidence | Scope |
|---|---|---|
| [038](research/038-tail-coverage.cjs) | [CI](https://github.com/SmitVadodariya/rattle/actions/runs/50462984091) | 65,600 fixed-width choices and 60,707 unsafe full-tail variants |
| [039](research/039-scalar-oracle.cjs) | [CI](https://github.com/SmitVadodariya/rattle/actions/runs/50463110872) | 65,585 scalar pairs, 65,571 distinguish the omitted term |
| [040](research/040-compare-scalar.cjs) | [Candidate crate](fixtures/scalar) and [CI](https://github.com/SmitVadodariya/rattle/actions/runs/50463409424) | Comparator accepts trailing whitespace. Require the exact digest for byte fidelity. |
| [041](fixtures/scalar/CONTRACT.md) | [Contract reference](../rattle/compiler/proving/statements/README.md) | Proposed total scalar function |
| [042](research/042-reduced-width.cjs) | [CI](https://github.com/SmitVadodariya/rattle/actions/runs/50468731614) | 87,380 small-width pairs and 81,530 differences |
| [043](tools/043-rvv.py) | [CI](https://github.com/SmitVadodariya/rattle/actions/runs/50476230652) | Variable vector lengths and scalar output audit |

### Arithmetic source audit

[Unsigned dispatch](../rattle/library/core/src/num/unsigned.rt) selects At32 for u32. [At32](../rattle/library/core/specs/Numbers/Int.antt) applies its predicate to 32 independently of usize_bits. The value clauses of [wrapping_add and wrapping_mul](../rattle/library/core/src/num/unsigned/arithmetic.rt) reduce the sum and product modulo 2^32, then delegate execution to [intrinsics](../rattle/library/core/src/intrinsics.rt). Composing the clauses gives (((a+b) % M) * b) % M. The remaining equality follows from subtracting a multiple of M before multiplication. [Auto](../rattle/library/core/specs/Lemmas/Auto.antt) includes integer rules and with_powers adds power bounds. Whether either solves the generated obligation remains open.

The [stage-zero run](https://github.com/SmitVadodariya/rattle/actions/runs/50469172106/job/155726032141) succeeded with a core-only probe. [Receipt](evidence/043-reference-receipt.json) preserves the reported executable hash and expected output metadata. The driver requires --unproved. The probe checks a widened expression and two sums via exit status. The full stdout fixture, MIR and dual-kernel verdict still require a suitable build environment.

### ARM64 observation

In [042 trial one](https://github.com/SmitVadodariya/rattle/actions/runs/50468731614/job/155724824818), W1R0 recorded 85314, 0, 1, 45757 in column order 00, 01, 10, 11. A release writer alone permitted one stale observation. W1R1 had zero across five trials. These C11 results inform backend design. The [language guide](../rattle/docs/GUIDE.md#threads) gives Rattle relaxed accesses stronger semantics, so direct translation to C relaxed accesses needs special scrutiny.

### Vector length selection

[RVV specification](https://docs.riscv.org/reference/isa/unpriv/v-st-ext) permits a balanced choice when the remaining length lies strictly between one and two capacities. With five elements and capacity four, a device may select three. Advancing by four then skips element three (zero based). The 036 loop advances by the returned length. For capacities 4, 8 and 16, enumeration and a recurrence agree on 1,535, 2,549 and 4,553 paths respectively over lengths 0–1024. A fixed-stride variant has 70 distinct unsafe transitions in those bounds.


For a capacity C, every ambiguous remainder is C+r with 1 ≤ r < C. The smallest permitted length is ceil((C+r)/2). The number of choices strictly below capacity is therefore floor((C−r)/2). Summing over r gives floor((C−1)²/4) unsafe transitions for a loop that advances by C. After one ambiguous choice, the remaining elements fit in one vector. This gives one path for lengths ≤ C or divisible by C and 1 + floor((C−(length mod C))/2) otherwise. The following independent check reproduced all three totals and tested the transition formula for capacities 1 through 256.

```python
for c in range(1, 257):
    count = sum(1 for n in range(c+1, 2*c) for v in range(1, c) if v*2 >= n)
    assert count == (c-1)**2 // 4
for c in [4, 8, 16]:
    print(c, sum(1 if n <= c or n % c == 0 else 1 + (c-n%c)//2 for n in range(1025)))
```

## Release audit and recovery

[043 run](https://github.com/SmitVadodariya/rattle/actions/runs/50476230652) · [Evidence](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50476230652-1) · [Audit code](tools/audit-releases.py) · [Recovery log](archive/2026-12-19-conversation-recovery.md)

The archive for **50475599195** is incomplete even though its outer checksum passes. Use [50475848697](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50475848697-1) instead. Its source checkout includes the workflow. The archive for **50476016133** preserves the failed audit that found the defect. Its manifest records failure. Neither counts as a successful test run.

The workflow now checks the source copy before publishing and again after downloading. Each new bundle contains sources.tar.gz, source-sha256.txt, native-status.txt and evidence from the executed steps. Extract sources.tar.gz into an empty directory for offline replay. The embedded source tree covers the research scripts, tools, fixtures and workflow. Use Git for the full source tree, index, receipts and project notes.

Add `[audit-history]` to a workflow-triggering commit to download prior research releases and record history.json. The audit compares 21 previous digests against Git records, checks manifest identity, verifies member inventories where present, tests embedded ZIP integrity and checks source hashes where bundled. Release checksums alone cannot establish independent provenance. The oldest six bundles have outer hashes only. Four synthetic negative controls cover an extra member, a mislabeled recovered ZIP, incorrect run identity and a bad outer digest.

## Committed inventory

**009–011 correction.** Of 948 changes observable at either checkpoint, 694 change final output and 254 disappear in the suffix. Another 52 have the same first result. See the [classification](standalone/README.md#077--which-mutations-change-final-output) and [010 timings](evidence/070-timing.json).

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

**073 review.** All 1,711 generated lanes used odd/even operands. The [supplement](evidence/073-coverage.txt) tested every low-byte pair in Wasm. The [archive check](evidence/072-targets.txt) compared the original rows and inactive bytes across 18 runs.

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

**077 review.** All [eight fresh x86-64 rows](evidence/077-audit.txt) had the required totals and zero stale release/acquire observations. The [archived counters](evidence/072-targets.txt) remain separate.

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

**073 review.** Generated rows selected two combinations of old parity, comparison success, desired parity and delta parity. The [supplement](evidence/073-coverage.txt) exercised all 16 combinations 128 times each on the saved Wasm module.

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

## Earlier outstanding items at 044

**20 December follow-up.** [083](evidence/083-fresh.txt) records retention of the recovered executables, fresh MIR and exact full output. [081](evidence/081-obligations.txt) covers the generated scalar library obligation. Independent recheck is still open.

[Extended stage-one trial](https://github.com/SmitVadodariya/rattle/actions/runs/50461026539) was running at this review. Retain the compiler executable, MIR and exact full fixture output on a suitable host. Check the scalar contract with AnTT and independently recheck eligible claims with both kernels. Native RV64, architecture-specific memory model checks and machine-checked backend refinement remain open. Historical transient binaries, complete assistant turns and some early logs remain unavailable. See the project recovery record for scope.


## 045–046: scalar proof and exact stdout gate

045: [successful dual-kernel run](https://github.com/SmitVadodariya/rattle/actions/runs/50476846668), source commit `6809619c9927a433d93cc445848c53afc8340d82`. Logs explicitly report `kernel: new`, `kernel: proved`, the scalar32 theorem and `passed`. The omitted-square negative control failed with TypeMismatch as required. Native nat extension enabled; this is a value-model theorem, not compiler refinement. Artifact ID 17305098582, ZIP SHA256 `fb9b72c51ce704402c0685ac0eb1feabe7010a4291921531e846199c91dc1518`; the original ZIP is now preserved in Git in the verified-models folder.

046: strict byte comparator integrated in ABI workflow commit `56d39361c5204911c5c7674d3be4952b581d2550`. Runs 15 negative controls and checks 65,585 rows against pinned receipt; archives source and both outputs. [CI run](https://github.com/SmitVadodariya/rattle/actions/runs/50477306319) passed the tests and failed to publish. See recovery above. Rust compatibility output is not Rattle output. Stage 1 extended trial remains in progress; stages 2–5 and compiler refinement remain open.


## 047 recovery closure
Run 50477820745 completed ABI, native and publish jobs successfully. Original scalar proof, ABI and native ZIPs recovered by ID and pinned SHA256; publication and download checksum verification passed. Permanent release: https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50477820745-1. Stage 1 still running at review. No full compiler proof claimed.
