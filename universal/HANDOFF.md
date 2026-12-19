# Rattle Universal engineering handoff

This independent fork is the shared engineering record. Follow the [baseline backlog](BASELINE.md). Upstream is a research preview and is not accepting contributions. No changes are sent upstream by default.

## Collaboration

| Owner | Responsibility | Output |
| --- | --- | --- |
| Thor, implementation | Bootstrap, source audit, compatibility fixes, experimental WASM/RISC-V/ARM64 backends, branch commits and engineering backlog | Small reversible changes tied to a specific revision, commands, test output, assumptions and explicit gaps |
| Research and independent review | Architecture research, mathematical correctness, proof and test methodology, independent assessment, and the hardware/software learning curriculum | Review of a pinned implementation, statements checked, counterexamples, findings and learning material |

The weekly research monitor is separate. It need not rerun a build or modify implementation branches. The implementation owner may document observed behavior and how to reproduce it; that is not an independent mathematical endorsement.

## Current queue

1. **R01 / stage 0 passed:** [stage-zero build](https://github.com/SmitVadodariya/rattle/actions/runs/50448296786). This gate builds and exercises the source-generated prerequisites, not the final Rattle compiler. See [host and checkout receipt](evidence/01-host-and-checkout.md).
2. **R01 / full baseline hardware gated:** Run stages 1–5, fixed-point equality, exact byte fixtures, and both regression suites on a suitable Linux x86-64/AVX2 sandbox. Use [run-baseline.sh](run-baseline.sh) and the [full run notes](evidence/03-windows-native-and-full-run.md). Record exact source revision, exit codes and executable digest. Independently recheck the correct claim before labelling it proved.
3. **Portability / one of four narrowed on an experimental branch:** [Native Windows proof](https://github.com/SmitVadodariya/rattle/actions/runs/50453315894/job/155676201977) now reports three invalid paths on `universal/windows-rust-filename`, not four. Native Windows support is not established. See the next section for what remains.
4. **Backends / held:** distinguish host portability from code generation. WASM32, RV64 and ARM64 have no new implemented or verified backend in this branch. Define the target, intended observation, trap and host/ABI assumptions, and differential oracle before new lowering.
5. **Review / open:** see [proof and skill notes](evidence/02-proof-and-skills.md). The initial question is whether the proposed observable behavior is sufficient for the intended example, not just whether the compiler terminates.

## Stage-zero receipt — 2026-12-19

[Job 155660368206](https://github.com/SmitVadodariya/rattle/actions/runs/50448296786/job/155660368206) passed at 05:32 UTC on source `1a563f5923758c2d2b19371f32892b506ffc424f`. Free public Linux runner: x86-64 / AVX2, 4 logical CPUs, 15 GiB reported RAM. The upstream-pinned Rust toolchain was `rustc 1.99.0-nightly (d453bdd8f 2026-08-14)`; Cargo's fresh optimized AnTT build took 10m 56s. The job ran the upstream source and mount generation and printed these SHA-256 digests:

```text
efcb1b95472a8d28bb61a9bf4a5fc387f0470f27c07ef65b1a7363ee0bb7d5db  build/cargo/release/antt
2a5acb1debb093a7256479eb12e43102df1d85501e24e9b339b794a7b73a36c5  build/compiler/backend/abi/tables/listings/src/lib.rt
180242328fc02ecc609820d0ad91d9f233a0bc90dbd76f1bfc8dd5a33c72cf61  build/compiler/proving/logic-hashes/src/lib.rt
0e92310cc98ea6b5630f5d78793fa0ecbf5cb9357672d3daf4491f361fc95bf2  build/compiler/cli/source-hash/src/lib.rt
```

The assembly printer reported three enabled native extensions. These are findings from one clean run, not a claim of independent reproducibility or a kernel proof. No final Rattle compiler, self-hosting, target backend or regression suite was tested by this job. GitHub forced the pinned checkout action from Node 20 to 24; it succeeded, and an action-runtime maintenance update is separate from the compiler result.

## Continuation evidence — 2026-12-19

- **Bounded stage-1 trial:** [run 50453114171](https://github.com/SmitVadodariya/rattle/actions/runs/50453114171) on `universal/stage-one-trial` (`c749221c929a12b55211f1097dd771d2f1cf91c4`) repeats clean stage 0 and then uses the upstream `compile_with_antt` unchanged, with one worker and a 60-minute ceiling on the stage-1 step. The first trial repeated Stage 0, admitted the seven declarations of its backend check (zero rejected/with holes; native extensions enabled), resolved names through `bootstrap`, and entered MIR translation with 2,679 planned batches. It reached the 60-minute cap (exit 124), with no Stage-1 executable. Refer to the longer retry below. A time or memory failure is an experimental result, not an excuse to lower its proof checks. These trials never attempt stages 2–5.
- **Compute screening:** [Public GitHub standard](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) has 16 GB nominal Linux RAM (15 GiB reported by our actual run); [larger runners are billed](https://docs.github.com/en/billing/concepts/product-billing/github-actions). [CircleCI Free](https://circleci.com/pricing/) does not offer the relevant xlarge Linux VM and has an [hourly job limit](https://circleci.com/docs/reference/configuration-reference/). [GitLab’s 32 GB hosted runner](https://docs.gitlab.com/ci/runners/hosted_runners/linux/) is Premium/Ultimate only. [Oracle Always Free](https://www.oracle.com/cloud/free/) has 1 GB AMD VMs or up to 12 GB ARM, not the required architecture/memory. None was enabled. An existing isolated x86-64 AVX2 host meeting the full baseline preflight is still the direct route to stages 1–5, the regression suites, and byte comparison.
- **First Windows filename change:** [atomic source commit](https://github.com/SmitVadodariya/rattle/commit/66c6b6ab4c2cff53732f40fed0a4957409ffeeac), validated candidate revision `7743a8259596006566c379d9417a321f100b3e6f`. `constructors.rs` has the identical blob as `con.rs` (`de87c8a48c23427d0e2503b9ea732e3d4a33e146`); `#[path = "constructors.rs"] mod con;` preserves internal Rust module imports. [Git for Windows 2.56.1](https://github.com/SmitVadodariya/rattle/actions/runs/50453315894/job/155676201977) rejected exactly three known paths using normal protection settings. The first harness likewise logged three but inherited the expected nonzero Git exit; corrected PowerShell CI reports its own verdict. All [20 Linux refiner tests](https://github.com/SmitVadodariya/rattle/actions/runs/50453315894/job/155676201832) passed, and an independent local Git diff recognized an exact `R100` rename. Not merged.
- **Why the remaining names are not renamed blindly:** `Names.antt` imports a public module `Con` by filename. Any alternative must preserve that public namespace and re-exports (including nested modules) while passing an actual AnTT check. The two `pushout_iso*.antt` entries are one vendored replacement and its relative symlink; agda2antt uses the basename as a declaration key in exact lookup and directory scans. A fix needs one reversible physical filename mapping used by every reader, along with tests that ensure the override is actually applied and emitted source stays unchanged. Do not weaken Git protections or discard either proof file.
- **Next namespace test and host audit:** [run 50453664574](https://github.com/SmitVadodariya/rattle/actions/runs/50453664574) on `universal/windows-antt-namespace` compares the same synthetic AnTT client across a filename-based and a public inline `Con` module. The synthetic fixture passed on the actual toolchain: both public expressions produced identical normal forms, and both variants rejected the private import. No real Mathlib files were renamed. The original full tree contains 1,281 Git symlinks (638 under AnTT, 545 Rattle, 98 x86-model), including `antt/mathlib/src`, and the AnTT allocator calls POSIX `mmap`, `mprotect`, and `munmap`. A successful Windows checkout is a separate milestone from native compilation and execution; do not treat Git link stubs as equivalent to a symlink.

## Longer Stage-1 retry — 2026-12-19

[Run 50461026539](https://github.com/SmitVadodariya/rattle/actions/runs/50461026539/job/155700413571), workflow-only source change `a7a953d3ad385201c483536417ebfadbde62a961`. Stage 1 has 330 minutes after fresh Stage 0; the whole job has [GitHub's 360-minute cap](https://docs.github.com/en/actions/reference/limits). The same upstream compiler, pinned toolchain and one-worker build are used. The only additions are a longer time limit, three-minute host/memory/MIR progress reports and final resource usage. No artifacts, cross-run caches, paid runners or production-branch changes. Label success only if the job emits the new executable digest and exits successfully; the native-extension caveat still applies.

## Handoff and change discipline

- One implementation writer per working branch. Before a change, read the branch head, latest applicable receipts and any relevant open review; do not overwrite someone else's commits or force-push to resolve a conflict.
- Reference the exact implementation commit in an independent review; keep observations separate from proposed fixes. Use another branch for changes from review when necessary.
- Treat CI "green" according to its named test: a successful defect reproducer means the defect exists, **not** that its fix works. Distinguish pending, reproduced, tested, and proved.
- Update the relevant evidence or backlog on a material result or blocker. Keep logs free of secrets or personal data. No duplicate check-ins are necessary when nothing changed.
