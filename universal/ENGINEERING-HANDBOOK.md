# Rattle Universal: engineering status, evidence and restart handbook

**Evidence snapshot: 20 December 2026.** This is the single entry point for the
work in this fork, supplementing the older [archive and replay map](https://github.com/SmitVadodariya/rattle/blob/4397df07dacfd30606e52512fec397fec20e6a2a/universal/ARCHIVE.md).
It links immutable reports and actual jobs rather than importing their raw logs.
The upstream source anchor is [`3237c1496bb7566637d2bacf51c67d8c984d4e56`](https://github.com/SmitVadodariya/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56).
Experimental branch gates do not imply a change to `main` or upstream.

## Scope at a glance

| Track | Verified | Still open |
| --- | --- | --- |
| Native Linux x86-64 bootstrap | Stages 1–5; exact Stage 4→5 byte fixed point | Independent full upstream regression and executable-wide proof |
| Original milestone 040 | Unchanged whole program on native x64 and official MIR interpreter; original scalar body on three restricted targets | Unchanged full entry on WASM/ARM/RISC-V, including runtime/printing |
| Portability kernels | Actual compiler-generated bounded MIR and dependency-specific differential gates | Target-neutral specialization, complete target ABI/ownership/drop, broader backends; native RV64 hardware untested |
| Native Windows | Clean experimental checkout and selected native MSVC components; measured evaluator and standalone memory prerequisites | Trusted Judge and complete native refiner, Windows Rattle linker/runtime/bootstrapping |
| Proof | A scoped theorem in both kernels; exact source-claim derivation in both kernels | Full `compiler_satisfies_claim` result remains **NOT_TESTED** |

Passing a job may mean only that it correctly observed a blocker. Reproducibility
means equal bytes, differential tests mean equal observations on the stated
corpus, and a checker acceptance means only its stated claim. None imply another.

## 1. Native bootstrap: acceptance and recovery

| Stage | Actual accepted boundary | Evidence and restart point |
| --- | --- | --- |
| 1 | Frontend saved 76 named crates, 2,679 planned MIR files and a 6,765-file checkpoint; backend verified and produced a native compiler. | [Both jobs](https://github.com/SmitVadodariya/rattle/actions/runs/50493443067), frontend artifact 17318199044 and [handoff](https://github.com/SmitVadodariya/rattle/blob/4397df07dacfd30606e52512fec397fec20e6a2a/universal/STAGE-TWO-CHECKPOINT.md). First single long job timed out; no accepted compiler from that attempt. |
| 2 | Exact 209-crate plan completed with four dependency-ordered slices after the real Core gate. All 629 saved outputs verified. | [Body/slice run](https://github.com/SmitVadodariya/rattle/actions/runs/50542433075) is red at final shell harness, not at these slices; immutable artifact 17333158143. [Link-only recovery](https://github.com/SmitVadodariya/rattle/actions/runs/50552739740/job/155985260458) passed exact CLI exit 1 / empty stdout / expected stderr; accepted artifact 17335778447. [Detailed recovery](https://github.com/SmitVadodariya/rattle/blob/4397df07dacfd30606e52512fec397fec20e6a2a/universal/STAGE-TWO-CHECKPOINT.md). |
| 3 | Restored body checkpoints, completed six disjoint optimizer shards and isolated x64 linker acceptance. | [Successful recovery](https://github.com/SmitVadodariya/rattle/actions/runs/50592992215/job/156111509513), artifact 17352727143. [Actual native fixtures](https://github.com/SmitVadodariya/rattle/actions/runs/50596048198/job/156120205481): alias exit 7, unit exit 0, no stdout/stderr. [Earlier queue and restart notes](https://github.com/SmitVadodariya/rattle/blob/4397df07dacfd30606e52512fec397fec20e6a2a/universal/STAGE-THREE-CHECKPOINT.md) are historical, not current status. |
| 4 | 209 O3 objects from 20 partitions plus accepted native ELF. Checked CLI and two real fixtures. | [Stage 4 optimizer/link](https://github.com/SmitVadodariya/rattle/actions/runs/50600474425/job/156134720853), artifact 17356070789. |
| 5 | Recursive equality of **837/837 products**: 627 front-end files, 209 O3 objects, 1 compiler. Same native fixture exits 7 / 0. | [Canonical fixed-point receipt](https://github.com/SmitVadodariya/rattle/blob/80a24a8f4b1f0007c221270f086dbf52be2cac49/universal/STAGE-FIVE-FIXED-POINT.md), [comparison and linker](https://github.com/SmitVadodariya/rattle/actions/runs/50602554108/job/156141044476), artifact 17356074679. |

Accepted Stage 5 native compiler SHA-256 is
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
Its 837-entry product inventory SHA-256 is
`95ba42e859cc4e83a1ec6f7f1cc87af7afaa302e04b66a37747d6e8551f241f4`.
When resuming, seal and verify the producing run, exact member set, compiler,
runtime image and hashes; replay only the failed gate. A cancelled job or
emitted-but-untested ELF is not an accepted checkpoint.

### Independent Stage 5 regressions · 20 December 2026

The [independent research record](https://github.com/SmitVadodariya/rattle/blob/5eac0aa403703d2c85d320eaeac8790ff62cbcb8/universal/RESEARCH-INDEX.md) verifies the two final compiler ZIPs and the retained inventory, then reproduces 28 baseline library products. The following Linux x86-64 runs used the accepted Stage 5 compiler. [Replay commands and scope](https://github.com/SmitVadodariya/rattle/blob/5eac0aa403703d2c85d320eaeac8790ff62cbcb8/universal/standalone/README.md).

| Check | Result |
| --- | --- |
| Direct native programs | [492 initial](https://github.com/SmitVadodariya/rattle/blob/5eac0aa403703d2c85d320eaeac8790ff62cbcb8/universal/evidence/090-native.txt) plus [73 additional](https://github.com/SmitVadodariya/rattle/blob/5eac0aa403703d2c85d320eaeac8790ff62cbcb8/universal/evidence/094-extra.txt) passed. The 565 cases are distinct. |
| MIR interpreter | [404 runs](https://github.com/SmitVadodariya/rattle/blob/5eac0aa403703d2c85d320eaeac8790ff62cbcb8/universal/evidence/090-mir.txt) matched expected outcomes and exact stdout. |
| Whole-program O3 | [50 runs](https://github.com/SmitVadodariya/rattle/blob/5eac0aa403703d2c85d320eaeac8790ff62cbcb8/universal/evidence/093-optimized.txt) matched baseline with fallback disabled. |
| Rejection diagnostics | [286 cases](https://github.com/SmitVadodariya/rattle/blob/5eac0aa403703d2c85d320eaeac8790ff62cbcb8/universal/evidence/092-errors.txt) under tests/errors each exited 1 with exact expected stderr. |
| Scalar library proof | [Theorem and typing](https://github.com/SmitVadodariya/rattle/blob/5eac0aa403703d2c85d320eaeac8790ff62cbcb8/universal/evidence/091-proof.txt) matched the earlier artifact digests. Both negative controls failed as expected. |

The 404 and 50 runs overlap the native cases. Of 576 direct program_test declarations in the selected folders, seven loopback and four processor-specific cases remain open. Generated declarations and other test families are outside that count. The unproved native links establish execution results only. The scalar proof assumes core contracts and leaves the executable-wide claim open.

### Additional regressions and local proof runner · 20 December 2026

[Checkpoint 095](https://github.com/SmitVadodariya/rattle/blob/157a60eee9678d54aa53cf728086b9a9a3cb3412/universal/evidence/095-generated.txt) adds 110 native executions from generated declarations and 77 rejection tests with exact diagnostic matches. Both foreign-image variants in tests/programs/assuming remain open. Together with the earlier table, the independent slice covers 1,129 program executions across modes and 363 rejection tests. Counts include repeated configurations of the same source. The 11 earlier manual exclusions remain separate.

[Checkpoint 096](https://github.com/SmitVadodariya/rattle/blob/157a60eee9678d54aa53cf728086b9a9a3cb3412/universal/standalone/vm/README.md) provides a local Multipass launcher for an existing x86-64 machine, a pinned source checkout, an optional verified Stage 5 artifact input, an ordered cache manifest and a dual-kernel run with listing, MIR, source comparison and assembly. The test driver names the 11 manual exclusions and both foreign-image cases. It also requests the upstream suites. The 64 GiB guest is the preferred configuration. Existing guest swap is an experimental fallback only.

[Five offline runner tests](https://github.com/SmitVadodariya/rattle/blob/157a60eee9678d54aa53cf728086b9a9a3cb3412/universal/evidence/096-preflight.txt) passed. The available workspace failed the memory and disk checks. No VM or paid resource was started. **The final compiler claim remains NOT_TESTED.** A successful source claim, fixed point or launcher self-test cannot close it.

## 2. Original 040: whole program vs scalar body

- **Whole program, native x64:** The accepted Stage 5 compiler linked the
  [unchanged original source](https://github.com/SmitVadodariya/rattle/blob/07bbbade47e6eb8d4cb93ab6f7f0884894d52ccc/universal/fixtures/scalar/src/main.rt)
  with real stdlib printing. Isolated exit 0, blank stderr, exactly **65,585
  lines / 704,099 bytes**. [Native report](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-SCALAR040.md) ·
  [native run](https://github.com/SmitVadodariya/rattle/actions/runs/50603431721/job/156143326139).
- **Whole program, official MIR interpreter:** E1 reused the exact original
  MIR plus seven pinned library units, returned 0, and matched native output
  and independent oracle exactly. The measured entry contains 122 typed
  statements, including 22 direct call sites resolved to 12 targets; its
  formatting, iteration and runtime remain real, not replaced with a print
  callback. [E1 report and actual call census](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-040-ENTRY-E1.md).
- **Scalar body only, non-x86:** L2 lowered unchanged `scalar040::scalar` with
  the actual resolved Core wrapping-add and wrapping-mul leaves. All 65,585
  outputs matched independently on WASM, native Linux AArch64 and RV64/QEMU.
  Drivers collect output; none runs original 040's main or stdlib printing.
  [L2 report](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-040-SCALAR-L2.md).

The original whole-program corpus SHA-256 is
`9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da`.
W1/N1's separate XOR fixture is not that corpus or program.

## 3. Compiler-generated portability gates

Where invoked below, WASM ran in Node, AArch64 ran on a native Linux ARM64
runner, and RV64 ran on an x86-64 host in QEMU user mode. Test drivers and
oracles are independently scoped; none is a full compiler target.

| Gate | Positive evidence | Boundary |
| --- | --- | --- |
| [W1](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-WASM-W1.md) / [N1](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-NATIVE-N1.md) | Actual typed XOR, 65,585 outputs on WASM, native ARM64 and emulated RV64, matching native x64 and oracle. | Straight-line scalar; unsupported calls refused. |
| [N2](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-SCALAR-N2.md) | Seven actual typed scalar effects across those same three runtimes; 4,265 pairs and 29,855 values per target. | Narrow wrapping arithmetic and selected bitwise/local patterns. |
| [C1](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-BRANCH-C1.md) / [C2](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-BRANCH-C2.md) | Two returning branches, then separate shared-local branch join; 4,265 cases each and real altered-control rejection. | No general control flow. C1 native abort is a rejection control, not a lowered target trap. |
| [L1](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-STATIC-CALL-L1.md) / [L2](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-040-SCALAR-L2.md) | One real statically resolved wrapping-add call (4,265 cases), then original two-leaf 040 scalar (65,585 cases), all three runtimes. | No generic ABI/calls or original top-level entry. |
| [M1](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-PRIVATE-STORAGE-M1.md) | One rooted two-u32 record, exactly three stores/two loads, 4,265 exact WASM comparisons; invalid bounds/alias/lifetime controls refused. | Private fixed-offset aggregate only. No claimed arbitrary memory. |
| [F1](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-LOOP-SWITCH-F1.md) / [P1](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-COMPOSE-P1.md) | Actual bounded five-trip WASM loop with two cases/default; separate real storage + control composition. 4,265 exact comparisons each; changing independent mechanisms changed the outputs. | No general control flow, calls, or full 040. |
| [I1](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-040-ITERATOR-I1.md) | Actual original iterator identities, typed `IntoIter`/Window/Slot/Option; 536 early-break/last-item/exhaustion native/interpreted matches. | Matched concrete u32 behavior only; not nontrivial Drop or target iterator ABI. |
| [J1](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-040-OPTION-J1.md) | Original native backend's eight measured layouts; actual rooted Core Option carrier in private WASM, 4,265 exact matches, two full-width invalid tags trapped before payload. | Native x64 geometry is native only; private Option is not an exposed target ABI. |
| [K1](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-TARGET-LAYOUT-K1.md) | All eight x64 layout rows byte-identical; opt-in WASM32 context validated by independent actual Clang/Node experiments for usize, pointer geometry and `[u32;7]`; separate cache identities enforced. | Not a replacement for the native layout engine; named iterator/ownership representations deliberately rejected. |
| [K2](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-BOUNDED-INDEX-K2.md) | Actual typed array projection under unsigned index<7, seven initial writes, one bounded load, 28-byte extent; 1,563 admitted and 2,702 refused cases. | Closed WASM array fixture, no generic indexing or move/drop. |
| [K3](https://github.com/SmitVadodariya/rattle/blob/7935a64a85d6fb70fe970e24cd7bc114ebb8bd5a/universal/STAGE-FIVE-ITERATOR-TRANSITION-K3.md) | Genuine original `next` transition. Baseline x64 calls Core next, specialized native code directly performs it; same 1,536 observations across both x64 modes, MIR interpreter and oracle. | No WASM iterator and no portable observer. Quick specialization is already x64-scoped, and logical slot consumption is not byte-zeroing. |

## 4. Windows: checkout, components, performance and trusted lifecycle

1. **Complete native Git checkout, not a bootstrap.** [Experimental checkout report](https://github.com/SmitVadodariya/rattle/blob/177ab3e2b615c867c1af230fba455741f56a7c59/universal/evidence/experimental-portable-overrides.md)
   and [run](https://github.com/SmitVadodariya/rattle/actions/runs/50612489208): **59,167** clean tracked entries, NTFS
   protections retained, original relative OS symlink and vendor blob verified.
   Converter regression: **176 passed** (174 unit + two integration).
2. **Native MSVC components.** [Component report](https://github.com/SmitVadodariya/rattle/blob/0b17b3ac18b0f2b1e382af7d84c9e9b016e3f54e/universal/evidence/native-win32-components.md):
   AnTT match compiler/tree 406 passed, one ignored. [Converter execution
   and Linux comparison](https://github.com/SmitVadodariya/rattle/actions/runs/50612946906): 28 declarations, five modules,
   all seven generated files byte-identical, no newline normalization or holes.
3. **Real Names.Con performance.** [Accepted ABBA report](https://github.com/SmitVadodariya/rattle/blob/3b1e5ae42652d4d7ad281fce7ba737891003c280/universal/evidence/standalone-con-accepted.md)
   and [corrected run](https://github.com/SmitVadodariya/rattle/actions/runs/50615024084/job/156179758532): legacy median 269.63 s /
   3,490,908 KiB; encoded 265.43 s / 3,490,182 KiB; 0.984× wall and 1.000× peak
   RSS, within declared 1.50× / 1.25× gates. All four cold passes freshly
   elaborated 2,945 imports, no holes/rejected, and agreed on named kernel
   declaration hashes. Two samples per spelling on one paired runner are
   **not** a general speed-up. The earlier source-inline candidate regressed
   and was not promoted.
4. **Evaluator and trusted kernel are distinct.** [Native refiner checkpoint](https://github.com/SmitVadodariya/rattle/blob/557f642fbc6eef1b9487b50ba9ad5add2414252c/universal/evidence/windows-native-refiner-checkpoint.md):
   locked MSVC evaluator/refiner libraries built; two original native evaluator
   tests passed (one exercises 30,000 seeds). The same [workflow](https://github.com/SmitVadodariya/rattle/actions/runs/50615079052)
   is red at the native trusted suite: real Judge still failed with **21
   Unix-only API errors**. Original Linux refiner/evaluator suite passed 61;
   that does not turn the native Judge red result green.
5. **Native memory prerequisite and Linux-owner lifecycle evidence.** The
   [standalone Win64 memory comparison](https://github.com/SmitVadodariya/rattle/blob/557f642fbc6eef1b9487b50ba9ad5add2414252c/universal/evidence/windows-judge-memory-contract.md)
   tested real commit/decommit/quota and the 64 MiB Job cap against a separate
   unchanged Linux raw baseline, not a port of the Judge. The [actual trusted
   Linux owner lifecycle](https://github.com/SmitVadodariya/rattle/blob/557f642fbc6eef1b9487b50ba9ad5add2414252c/universal/evidence/windows-judge-owner-lifecycle.md)
   observed a real reply and injected the existing memory limit before the
   first post-reply reset mutation. The failed owner was not pooled, one Door
   closed, a different Door accepted a subsequent valid frame, and unused
   shared table credits did **not** disappear with local retirement. Healthy
   reuse and machine Pen transfer were observed; failed replacement at a
   tight cap was not. The report separates logical reservation accounting
   from physical committed bytes. No native trusted kernel changes were made.

## 5. Proof and remaining acceptance order

- The [two-kernel bounded bootstrap theorem recheck](https://github.com/SmitVadodariya/rattle/actions/runs/50477866876/job/155753221380)
  accepted its scoped theorem only. It does not establish compiler correctness.
- The [original `compiler/cli/verified` source-claim report](https://github.com/SmitVadodariya/rattle/blob/ea3a659aab2dadb7a129ecf9a72f9f1bac9e6ca2/universal/VERIFIED-CLAIM-RECHECK.md)
  and [job](https://github.com/SmitVadodariya/rattle/actions/runs/50613994577/job/156176501131) accepted source elaboration
  and its correctly typed witness in both AnTT kernels. A wrong Boolean
  witness failed with `ExpectedDataType`. Receipt remains
  `compiler_satisfies_claim NOT_TESTED`. The upstream dual-kernel final
  estimate is about **41 GB** checker working memory; the actual free runner
  reported 15 GiB usable RAM. Longer time or more disjoint small runners
  cannot increase one checker's working memory.
- **Portability next:** expose a genuinely read-only pre-target typed
  specialization boundary; establish explicit target layout and cache
  authority for real Window/Slot and Option; verify logical live-slot move,
  real Drop/cleanup and nested iteration; then integrate original runtime
  startup/formatting/output. Do not substitute counters or output shims for
  the unchanged program. Retain native AArch64 versus emulated RV64 labels
  until independently verified on appropriate hardware.
- **Windows next:** validate safe owner retirement and shared-resource
  accounting at a tight quota; prove commit before any live borrow and
  cleanup without losing a valid reply; then run unchanged native trusted
  Judge positive/negative and refiner cases plus independent Linux parity.
  Only after that, address native Rattle platform runtime, linker and
  self-hosting. Do not substitute a shim or relax protections/quotas.
- **Proof next:** when a sufficiently provisioned approved runner exists,
  preserve ordered verdict-chain checkpoints and exact original listing/MIR
  pins; execute the final recheck with both kernels. Accept only if both
  no-axiom statements, MIR comparison, source-spec comparison and assembly
  pass. No paid or larger runner was used by these reports.

## 6. Where artifacts live and how to hand off

- **Git:** source, small immutable reports, accepted/failed gate history,
  hashes and selected already approved public receipts. Link the relevant
  report's full commit SHA, not a moving branch alone. A normal clone does
  not include all Actions outputs or all release assets.
- **Actions:** job records and artifact IDs give precise run provenance;
  binaries, detailed runtime logs and many complete ZIPs expire per workflow
  retention. Where a clean independent bundle is already in an approved Git
  branch or release, the individual report links it and pins its digest.
- **Owner-private backups:** larger verified bundles deliberately stay out of
  the public repository. No private links, credentials, transcripts or
  private data are needed to follow this handbook. Retrieve an approved
  owner copy separately if a provider's artifact has expired.
- **Verification discipline:** verify the exact provider ZIP digest and member
  inventory, record compiler/runtime and actual target independently, retain
  source inputs and denial/failed receipts, then tie acceptance to a real
  execution or proof. Keep historical failures labeled as such and do not
  rerun intact earlier work merely to regenerate a log.
