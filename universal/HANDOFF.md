# Rattle Universal engineering handoff

This independent fork is the shared engineering record. Follow the [baseline backlog](BASELINE.md). Upstream is a research preview and is not accepting contributions. No changes are sent upstream by default.

## Collaboration

| Owner | Responsibility | Output |
| --- | --- | --- |
| Thor, implementation | Bootstrap, source audit, compatibility fixes, experimental WASM/RISC-V/ARM64 backends, branch commits and engineering backlog | Small reversible changes tied to a specific revision, commands, test output, assumptions and explicit gaps |
| Research and independent review | Architecture research, mathematical correctness, proof and test methodology, independent assessment, and the hardware/software learning curriculum | Review of a pinned implementation, statements checked, counterexamples, findings and learning material |

The weekly research monitor is separate. It need not rerun a build or modify implementation branches. The implementation owner may document observed behavior and how to reproduce it; that is not an independent mathematical endorsement.

## Current queue

1. **R01 / active:** [stage-zero build](https://github.com/SmitVadodariya/rattle/actions/runs/50448296786). This gate builds and exercises the source-generated prerequisites, not the final Rattle compiler. See [host and checkout receipt](evidence/01-host-and-checkout.md).
2. **R01 / hardware gated:** Run stages 1–5, fixed-point equality, exact byte fixtures, and both regression suites on a suitable Linux x86-64/AVX2 sandbox. Use [run-baseline.sh](run-baseline.sh) and the [full run notes](evidence/03-windows-native-and-full-run.md). Record exact source revision, exit codes and executable digest. Independently recheck the correct claim before labelling it proved.
3. **Portability / reproduced, not repaired:** [Windows Git rejected four paths](https://github.com/SmitVadodariya/rattle/actions/runs/50448505920/job/155661036737) predicted by an independent Linux tree inventory. Prepare a branch-scoped change with import and vendored-reference mapping and a positive real Windows checkout test; re-run Linux baseline before proposing merge.
4. **Backends / held:** distinguish host portability from code generation. WASM32, RV64 and ARM64 have no new implemented or verified backend in this branch. Define the target, intended observation, trap and host/ABI assumptions, and differential oracle before new lowering.
5. **Review / open:** see [proof and skill notes](evidence/02-proof-and-skills.md). The initial question is whether the proposed observable behavior is sufficient for the intended example, not just whether the compiler terminates.

## Handoff and change discipline

- One implementation writer per working branch. Before a change, read the branch head, latest applicable receipts and any relevant open review; do not overwrite someone else's commits or force-push to resolve a conflict.
- Reference the exact implementation commit in an independent review; keep observations separate from proposed fixes. Use another branch for changes from review when necessary.
- Treat CI "green" according to its named test: a successful defect reproducer means the defect exists, **not** that its fix works. Distinguish pending, reproduced, tested, and proved.
- Update the relevant evidence or backlog on a material result or blocker. Keep logs free of secrets or personal data. No duplicate check-ins are necessary when nothing changed.
