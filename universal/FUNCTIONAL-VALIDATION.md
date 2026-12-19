# Independent functional-validation scope

Cutoff: public `universal/independent-research` at [07bbbade](https://github.com/SmitVadodariya/rattle/tree/07bbbade47e6eb8d4cb93ab6f7f0884894d52ccc/universal/research), through milestone 040. Includes 39 public tracked research files (35 runnable scripts/programs and four notes), plus related historical CI/output evidence. Pre-reviewed scope: arithmetic, calling and memory semantics, test-only allocation and concurrency models, vector tails and compiler portability. Side channels, vulnerabilities, cryptanalysis, private attachments and unrelated project material are outside this validation.

The workflow explicitly allowlists source that was reviewed and pins that source. It does not run binaries downloaded from Releases. Historical bytes are processed as data; fresh binaries are built from the reviewed source in fresh runners. The original research branch and active bootstrap are untouched.

This matrix distinguishes fresh execution, independent oracles, documentary checks, sampled observations, known limitations and blocked work. Compiler-generated code or a checked proof is credited only with the corresponding evidence.

## Verified results

- [x86-64/WASM and cross-emulator CI](https://github.com/SmitVadodariya/rattle/actions/runs/50464819666/job/155712358682) passed all **35** reviewed executable files (30 JavaScript, four Python and one C). Numeric counts distinguish supplied fixture checks from new oracles below.
- [Native ARM64 CI](https://github.com/SmitVadodariya/rattle/actions/runs/50464819666/job/155712358809) independently built and ran fresh source on Neoverse-N2; deterministic bytes matched oracles and prior native evidence. No archived executable was run.
- [Historical output verification](https://github.com/SmitVadodariya/rattle/actions/runs/50464964035/job/155712817710) inspected the 19 pinned release archives, including checksum-matched recovered ZIPs, and made **321** retained output/trace comparisons: 168 ABI outputs, 26 full loop buffers, 17 worker traces, 36 atomic buffers, seven order tables, 38 observation files and 29 vector buffers. This includes repeated records from different runs, not 321 unique experiments. Old bundles without serialized inputs/outputs of these families can be checked only through the available logs and a fresh rerun; they were not given byte-level replay credit.
- None of these results is a Rattle bootstrap pass, a compiler-produced target result, or a machine-checked backend proof. Stage 1 remained separate. No paid runner or original code changes.

## Per-output evidence matrix

“Rerun” means the exact reviewed implementation and supplied checks ran on clean, pinned source. “Count check” means an independently calculated corpus size or invariant, not a second implementation of all semantics. “Independent” means a separately written oracle/algorithm or a separate physical architecture actually checked the indicated outputs. Absence of output or an unrun theorem is not a pass.

| Item | Output | Verified evidence | Limit / remediation |
| --- | --- | --- | --- |
| 001 | Target/assurance proposal | Documentary; Git/chat record | No implementation or theorem passed here. |
| 002 | Assurance and recheck notes | Documentary; upstream gates identified | No soundness or both-kernel verdict; the described full run has not happened. |
| 003 | WASM i32 add/subtract/multiply | Rerun + count check: 196,971 comparisons; 65,280 differing add/sub cases | No Rattle lowering tested. |
| 004 | WASM i32 div/rem/shifts | Rerun + count check: 491,575 cases and 1,064 traps | WASM runtime vs supplied mathematical reference. |
| 005 | WASM loads and allocation example | Rerun + count check: 65,541 load cases, eight traps and five policy checks | The small policy example is not a general MIR allocation/provenance proof. |
| 006 | WASM stores and memory growth | Rerun + count check: 131,070 stores, 11 traps, three growth cases | Checks written data, neighboring bytes, old data after growth and zero initialization. |
| 007 | WASM control/compare/conversions | Rerun + count check: 774,563 comparisons, conversions, branches, loops and calls | Finite standalone corpus. |
| 008 | WASM i64 integer operations | Rerun + count check: 899,197 cases, including 1,056 traps | No Rattle lowering tested. |
| 009 | Differential WASM programs | Rerun + independent mutation corpus: 64,000 runs over 1,000 programs | Four malformed model inputs rejected; only the encoded instruction subset tested. |
| 010 | Boundary and prefix mutation tests | Rerun + independent exact seeded reconstruction: 657 random, 658 with boundaries, 948 with prefix | These are detections, not bugs found in a deployed compiler. |
| 011 | Remaining 52 synthetic mutations | Rerun + independent census and same-local AND/OR identity check | Equivalence applies to those 52 first-operation substitutions and unchanged deterministic suffixes only. |
| 012 | WASM recursion and typed table calls | Rerun: 257 values, 1,028 table traps, two decoder rejections | The supplied small interpreter and actual WASM agree; not a general table proof. |
| 013 | RV64M and WASM div/rem | Rerun: 17,724 ordinary, 224 zero-divisor and four overflow cases | Standalone RV64M model vs actual WASM. The full corpus was not run on physical RV64. |
| 014 | RV64I integer, memory and branch subset | Rerun + count check: 2,304 ALU/branch, 132 accesses, 11 bounds and 257 array cases | The array kernel was also exercised through QEMU in 024; no whole-ISA claim. |
| 015 | ARM64/RV64/WASM comparison | Rerun: 6,408 ALU, 4,096 chains, 6,132 ordinary, 272 zero and four overflow cases | ARM and RV software models for this corpus; the WASM runtime really ran. |
| 016 | ARM64 array sum | Rerun + count check: 1,028 cases and two controls; independent full-buffer QEMU check in 024 | Fixed-word decoder; not a general decoder. |
| 017 | Three-target array sum and note | Rerun + count check: 1,028 cases/3,084 target runs; actual ARM/RV words checked by 024 | The note predates the current code. The pinned script imports the 016 fixed-word ARM interpreter, not a bare semantic loop. |
| 018 | Recursive ABI and ninth argument | Rerun + count check: 260 cases across three model/runtime targets, 12 controls; physical bytes not claimed | The separately built QEMU callers in 019 exercise six depths per native ABI. |
| 019 | ARM64/RV64 ELF ABI callers | Rerun and independent result-bytes check: 12 executions; independently checked 168 retained outputs | QEMU user mode, not physical machines. |
| 020 | Floating min/max and signed zero | Rerun: 484 checks; raw op differed on 80 single-NaN and four signed-zero cases; compare/select matched | No NaN payload, strict-mode proof or integrated Rattle code. |
| 021 | Block pointer/provenance abstraction | Rerun + count check: 2,840 encoding/mix cases and 13 policy checks | Executable toy model; does not prove full target pointer safety. |
| 022 | WASM SIMD byte masks and add | Rerun + count check: 65,536 masks, 1,024 add vectors, one partial-mask example | Actual WASM SIMD; separate from compiler lowering. |
| 023 | Engineering/semantic review notes | Documentary and selected numerical tests rerun above | Historical references checked as scoped claims; not an independent kernel soundness proof. |
| 024 | ARM/RV array ELF outputs | Rerun and independent little-endian oracle: 1,028 sums and all 544,832 bytes per target; 26 retained buffers | Inputs, result slots and guards checked. Emulated ARM/RV. |
| 025 | Floating add/sub/mul/div rounding | Rerun: 10,896 binary32 and 10,896 binary64 checks against Python exact fractions | The original exact rational oracle was rerun; operands are finite; no NaN payload or fused-op proof. |
| 026 | Evidence/replay write-up | Documentary; its 019, 024 and 025 numerical outputs re-executed above | The bootstrap warning is still current. |
| 027 | Sequential consistency store-buffer toy | Rerun + independent schedule count: six interleavings, no both-zero outcome | Not the real x86 memory model. |
| 028 | Bounded TSO and forwarding | Rerun + independent outcome enumeration: four vs three outcomes; four forwarding states | A small FIFO/ordering model, not complete ISA evidence. |
| 029 | Two-caller CAS/split model | Rerun + independent count: six schedules, 0 vs 4 double successes | Synthetic specification comparison, not a claim about any deployed application. |
| 030 | Single-agent WASM atomics | Rerun + count check: 252 functional checks and eight traps | Not a concurrent consistency test. |
| 031 | WASM-worker contention | Rerun + independent fresh/archived trace checker: 1,024 races, 65,536 tickets | Tests uniqueness, ordering and per-round invariants; no scheduling-distribution inference. |
| 032 | Trace replayer | Rerun and separate checker: original replayer rejected three corrupted controls; 17 retained traces checked | Trace consistency, not a claim about which historical executable originally ran. |
| 033 | Four-target atomics | Rerun + independent exact bytes: 256 rows each across WASM, x64, QEMU ARM and QEMU RV; native ARM also rebuilt | No liveness or cross-architecture memory-order proof. |
| 034 | Message-passing order model | Rerun + independently recomputed 24/12/12/6 candidate orders and 6/1/1/0 stale counts; assembled snippets checked | Small four-event projection, not a formal native architecture model. |
| 035 | C11 atomic contention samples | Fresh x64/ARM-QEMU/RV-QEMU execution and independent outcome/count checks: 1,572,864 observations | Linked observations are not independent statistical trials. Native ARM is 037. |
| 036 | WASM/NEON/RVV vector tails | Rerun + independent full-buffer check: 2,145 lanes/57,024 bytes per configuration across five configurations; fresh ARM native | QEMU RVV widths 128/256/512 do not substitute for physical RVV hardware. |
| 037 | Native ARM CI milestone | Fresh native Neoverse-N2 rebuilt 033 and 036 from source, matched archived bytes, and checked 2,621,440 new threaded observations | Historical witness showed three relaxed-only stale observations; none appeared in this fresh run. Neither result estimates a probability. |
| 038 | Vector-tail coverage model | Rerun + independently computed case/negative counts: 65,600 configurations and 60,707 rejected full-tail plans | Finite coverage arithmetic, no complete ISA memory-bound guarantee. |
| 039 | Scalar wrapping oracle | Rerun + independent Python expansion: 65,585 rows, and 65,571 differed under the omitted-term variant | No compiler-generated scalar output used. |
| 040 | Scalar comparator and candidate Rattle fixture | Comparator accepted 65,585 independent Python rows and rejected a changed row. A later [core-only x86-64 reference executable](SCALAR-COMPILER-VALIDATION.md#executed-reference-path-result) ran all 65,585 cases successfully inside its cage. | Original 040 stdout, self-hosted compiler, corresponding MIR and proof remain unverified. |

## Preserve and follow up

The compiler-facing gate is still to produce a real Rattle binary, execute 040’s pinned fixture and archive the output alongside the independent comparator. Only then proceed to its actual MIR, target artifacts and any applicable independent proof recheck. Preserve the differences between paired-model checks and hardware results. Repair the stale 017 method note in the research branch when its owner next edits it; it does not invalidate the verified 017 outputs. Failed native-run log retention is also still open. See [archive map](ARCHIVE.md).
