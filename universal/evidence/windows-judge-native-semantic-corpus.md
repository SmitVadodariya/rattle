# Windows Judge: unchanged broader semantic corpus

**Release status: held.** The ordinary startup, multi-session, fixture and Door acceptance results in [the clean-candidate checkpoint](./windows-judge-clean-candidate.md) remain valid. They do not establish all original semantic workloads work on Windows. This is a public API classification of actual outcomes, not an overflow reproduction, conjectured proof result, or full compiler verdict.

## Reproduce and compare

- Source: [`755c69f22d32bf734fa75b26e0af5a4d27de0871`](https://github.com/SmitVadodariya/rattle/commit/755c69f22d32bf734fa75b26e0af5a4d27de0871), after LF normalization of the original text fixtures. No feature flags or runtime overlays in either baseline. From `antt`, run `cargo test --release --locked -p antt-judge --test antt_judge_runs -- --test-threads=1`.
- [Linux x86-64 raw run](https://github.com/SmitVadodariya/rattle/actions/runs/50849122717/job/156941155815): **32 passed, 0 failed, 0 ignored** (7.43 s).
- [Windows x64/MSVC raw run](https://github.com/SmitVadodariya/rattle/actions/runs/50849122717/job/156941156266): **23 passed, 9 failed, 0 ignored** (3.55 s). All nine failures had resource-limit verdicts instead of the asserted acceptance or rejection. There was no incorrect acceptance in these nine failures.
- [Isolated diagnostic](https://github.com/SmitVadodariya/rattle/actions/runs/50849927891/job/156943935518) reproduced **23 passed, 9 failed** (4.37 s). Only the test client's `common::answers` printed the beginning of an existing public reply before its unchanged first-byte return. Kernel, resource caps, data, and expected answers were not modified. The native receipt is a run, not emulation.
- All **12** printed class-3 transactions belonging to the nine failed tests were `[3,7,…]`: [`Limit::Memory = 7`](https://github.com/SmitVadodariya/rattle/blob/755c69f22d32bf734fa75b26e0af5a4d27de0871/antt/kernels/judge/src/limit.rs). Per [the response encoder](https://github.com/SmitVadodariya/rattle/blob/755c69f22d32bf734fa75b26e0af5a4d27de0871/antt/kernels/judge/src/door.rs), the next three unsigned varints are accounted bytes, limit-specific bound (zero for Memory), and accounted steps. All showed nonzero bytes and steps: evaluation started; these are not Kernel admission refusals, stack limits, frame-byte limits, or step limits.

| Original failing test | Limit responses | Requested steps | Requested bytes | Accounted bytes at first limit | Accounted steps at first limit |
|---|---:|---:|---:|---:|---:|
| `a_link_of_a_long_run_takes_nothing_from_dear_calls` | 1 | 33554432 | 1073741824 | 7148864 | 79808 |
| `an_object_of_very_many_parts_keeps_them_all` | 3 | 8388608 | 1073741824 | 16717592 | 60614 |
| `code_for_few_arguments_is_not_run_at_many` | 1 | 8388608 | 1073741824 | 16817360 | 87052 |
| `shared::a_tube_that_comes_to_a_numeral` | 1 | 4194304 | 268435456 | 16776896 | 263223 |
| `shared::a_yes_over_long_lists` | 1 | 8388608 | 268435456 | 16776680 | 376598 |
| `shared::an_argument_that_the_last_case_forces_through_a_call` | 1 | 8388608 | 268435456 | 16778264 | 50447 |
| `shared::arguments_that_apply_the_hypothesis` | 1 | 8388608 | 268435456 | 16778272 | 54259 |
| `the_length_of_each_tail_of_a_long_list_is_found_once` | 2 | 33554432 | 1073741824 | 16776904 | 209667 |
| `the_operations_answer_at_literals_alone` | 1 | 33554432 | 1073741824 | 9687376 | 231522 |

Do not confuse the reported bytes with Windows working set, private commit or aggregate usage. In the running candidate [startup planning](https://github.com/SmitVadodariya/rattle/blob/755c69f22d32bf734fa75b26e0af5a4d27de0871/antt/kernels/judge/src/windows_budget.rs#L247-L275), the largest evaluator heap is 524,288, 1,048,576, or 2,097,152 words according to usable commit. Independent kernels must share the same existing 256 MiB process-managed backing allowance, in addition to OS and job limits. A caller requesting 1 GiB for its frame cannot override those bounds.

## What stopped each evaluation

[Native geometry receipt, same 23/32 result](https://github.com/SmitVadodariya/rattle/actions/runs/50850324465/job/156945322172). This runner logged only the existing decision's scalar room counters plus the existing available-managed-bytes observation; it did not change allocation, arithmetic, cap, job configuration, fixtures or expected results. The original uninstrumented run above remains the acceptance authority.

Every one of the 12 terminal Memory observations reached **current room = previous attempt = next attempt = maximum = 2,097,152 words**. At those exact observations the shared managed-backing counter still reported **219,611,136 bytes free** (three responses from the wide-object test) or **232,652,800 bytes free** (all nine other responses). The per-Hand ceiling stopped further growth; exhaustion of the aggregate 256 MiB ledger was **not** the observed limit. These counter values are not OS commit availability or permission to lift either limit.

This narrows the engineering task: measure the evaluator's working arrays on these original workloads, then investigate a more compact representation or revised ownership plan with equivalent per-Hand and shared protections. The test does not establish that an optimization is possible, or how much a complete workload needs to finish. No resource guard was increased.

## Acceptance for any proposed repair

Keep the process-wide backing cap, independent-kernel accounting, negative controls, Job pressure/retirement semantics, default startup, immutable fixture bytes, and original expected verdicts. Require the unchanged 32/32 semantic corpus from the same native MSVC build, in addition to existing Door and multi-session results and a passing control Linux run. A more compact working set or a separately reviewed checked-growth design could be studied; neither is implemented or demonstrated by these results. A larger host alone does not lift the cap in this candidate. The separate full proof runner and CLI blockers are unchanged. Nothing was merged to main.
