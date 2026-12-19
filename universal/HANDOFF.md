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
2. **R01 / hardware gated:** Run stages 1–5, fixed-point equality, exact byte fixtures, and both regression suites on a suitable Linux x86-64/AVX2 sandbox. Use [run-baseline.sh](run-baseline.sh) and the [full run notes](evidence/03-windows-native-and-full-run.md). Record exact source revision, exit codes and executable digest. Independently recheck the correct claim before labelling it proved.
3. **Portability / reproduced, not repaired:** [Windows Git rejected four paths](https://github.com/SmitVadodariya/rattle/actions/runs/50448505920/job/155661036737) predicted by an independent Linux tree inventory. Prepare a branch-scoped change with import and vendored-reference mapping and a positive real Windows checkout test; re-run Linux baseline before proposing merge.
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

## Handoff and change discipline

- One implementation writer per working branch. Before a change, read the branch head, latest applicable receipts and any relevant open review; do not overwrite someone else's commits or force-push to resolve a conflict.
- Reference the exact implementation commit in an independent review; keep observations separate from proposed fixes. Use another branch for changes from review when necessary.
- Treat CI "green" according to its named test: a successful defect reproducer means the defect exists, **not** that its fix works. Distinguish pending, reproduced, tested, and proved.
- Update the relevant evidence or backlog on a material result or blocker. Keep logs free of secrets or personal data. No duplicate check-ins are necessary when nothing changed.
