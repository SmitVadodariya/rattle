# Accepted native Core-only semantic execution of the exact MIR

**All seven scoped cases passed on both native hosts.** The same original typed MIR drives a bounded structured scheduler using upstream Rattle primitive statement denotation, argument/return model checks, storage operations and byte/provenance memory. The scheduler keeps one small statement tree at a time instead of expanding the whole compositional function tree. It handles only the actual structured MIR forms used in these fixtures. There is no claim of equivalence for arbitrary MIR or all possible semantic schedules.

| Case | Independent expected and observed on both hosts | Observed calls / allocations / frees / loads / stores / live |
| --- | --- | --- |
| Conditional entry | 7 | 1 / 6 / 6 / 5 / 6 / 0 |
| Imported entry | 19 | 1 / 2 / 2 / 2 / 2 / 0 |
| Direct conditional, false, 7 vs 2 | 2 | 0 / 3 / 3 / 2 / 3 / 0 |
| Direct conditional, true, 23 vs 251 | 23 | 0 / 3 / 3 / 2 / 3 / 0 |
| Direct import helper, upper u8 | 255 | 0 / 1 / 1 / 1 / 1 / 0 |
| Missing function | model fault | expected control, no value |
| Zero fuel | fuel-exhausted | expected control, no value |

Every host evaluator command exited **0**; for the last two cases that means it successfully returned the expected diagnostic outcome, not that the modeled program returned a value. The four cases previously completed by the whole compositional tree yielded exactly the same stdout and statuses in the structured scheduler, including their detailed operation counters. All nine portable files matched byte-for-byte between native ARM64 and native x86-64. Independent readback verified both raw ZIPs, original source and MIR, actual commands, separate per-case stdout/stderr/exit codes, all comparisons and hardware labels.

- Tested source: [0f146900552bc7060e93a9210b1469dee3e9e6c6](https://github.com/SmitVadodariya/rattle/tree/0f146900552bc7060e93a9210b1469dee3e9e6c6/universal/ports/arm64/core-mir-semantics).
- [Native ARM64](https://github.com/SmitVadodariya/rattle/actions/runs/50863950970/job/156992891711), [native x86-64](https://github.com/SmitVadodariya/rattle/actions/runs/50863950970/job/156992892042), [CI byte parity](https://github.com/SmitVadodariya/rattle/actions/runs/50863950970/job/156993317045). All passed. Maximum process RSS across the seven cases was **169,044 KiB (ARM64)** and **173,212 KiB (x86-64)**, both under 170 MiB. These are observations for the scoped scheduler, not a performance claim about all programs.
- Original archives: ARM64 artifact 17465695600, 18632 bytes, SHA-256 `ca4f36f3e8aa53f683fb4811afbc26f01a0f47a3d5b472b722c4b45287dc241f`; x86-64 artifact 17466100168, 18643 bytes, SHA-256 `2107c0fdb70539de8fa6d30e48ad4a4453a5ce6c260a541976d1bf3975063615`. Use `python3 check.py semantics-aarch64.zip semantics-x86_64.zip` to recheck without executing the model. To additionally compare the four common outputs with the original whole-tree run, append `../arm64-core-mir-semantics-partial/partial-aarch64.zip ../arm64-core-mir-semantics-partial/partial-x86_64.zip`.
- The [first export/global step-limit attempts](../arm64-core-mir-semantics-diagnostics/README.md), [partial whole-tree results](../arm64-core-mir-semantics-partial/README.md), [10 GiB whole-tree exhaustion](../arm64-core-mir-semantics-more-diagnostics/README.md), and [structured admission history](admission-history/README.md) remain labeled as failures or partials, not superseded measurements made to look successful.

**Boundary:** The evaluators ran on real ARM64 and x86-64 hosts, while the original modeled target remained x86_64. No generated target binary was executed, no ARM64 backend was claimed, and no full compiler proof or paid machine was used. `main` was untouched. An ARM64 ELF running these exact cases or a general proof is a separate gate.
