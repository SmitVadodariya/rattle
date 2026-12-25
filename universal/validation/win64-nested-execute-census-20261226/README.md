# Strict Windows Judge: native nested-execution census

**Result: cause localized, not fixed.** [Original strict suite](https://github.com/SmitVadodariya/rattle/actions/runs/51844566574) at `7098f438c5bbbedc54748eb3fd8a187c13d131b2`: Linux 32/32, Windows 31/32. [Observation-only CI](https://github.com/SmitVadodariya/rattle/actions/runs/51847220414), attempt 1, at `264247dd906c741014baace4fea80464d93ea691`: both collection jobs succeeded. They are **not** two passing suites.

The exact original fixture is `the_length_of_each_tail_of_a_long_list_is_found_once`. No evaluator change, raised limit, skipped case or main-branch change is part of this archive. Both runs used the same assertion source, SHA-256 `70c1e1af0a2a3e089c54ad214e3f9d6cf2c46bcdd05117dd8c87325fe6cf8462`.

| Native host | Job | Original / instrumented exits | Captured wire frames | Members / internal SHA-256 entries |
|---|---:|---:|---:|---:|
| Windows Server 2025 | 160291490311 | 101 / 101 | 31 | 102 / 101 |
| Ubuntu 24.04 | 160291490019 | 0 / 0 | 93 | 290 / 289 |

The unchanged GitHub artifact ZIPs alongside this note retain the exact original assertion source, toolchain record, baseline log, instrumentation patch, instrumented log, original fixture input and every captured request, response and open/closed outcome. The internal manifests, member CRCs, and outer digests were checked. Consult each ZIP's `summary.json` and `allocation-records.json` for machine-readable records.

| ZIP | Bytes | SHA-256 |
|---|---:|---|
| `nest-execute-census-windows-2025-51847220414-1.zip` | 42,378 | `cb598219562d6e305e0cabd8de0b2c15ba74926de3aa18aad795b09a24f4f595` |
| `nest-execute-census-ubuntu-24.04-51847220414-1.zip` | 78,944 | `aae253679cf5e15331b618b75060a2f4e6cbe37709da3af437ae871c81bbd0f9` |

## What retained the stack

At the recorded Windows peak, 131,072 context words + 1,957,818 words in suspended executions + 8,196 words in the active execution = **2,097,086**. The first larger recorded refusal was at 2,097,090 (8,200 active). Of the suspended words, **108,767 eliminator activations × 18 = 1,957,806** and one original call activation accounts for 12. There were 108,768 simultaneous natural-number addition operations. Thus 99.58% of the above-context high-water footprint was **suspended executions**, not the currently executing activation. Ubuntu's largest fixture repeated the structure: 299,998 eliminator activations × 18 = 5,399,964, plus a 12-word call, 8,209 active and 4,194,304 context = 9,602,489.

Source mapping: the observer records the **entry value** of `execute`, not a return address or currently executing opcode. The declaration order in [value.rs](https://github.com/SmitVadodariya/rattle/blob/264247dd906c741014baace4fea80464d93ea691/antt/kernels/judge/src/value.rs) maps 58 to `Elim` and 44 to `Call`. In [native.rs](https://github.com/SmitVadodariya/rattle/blob/264247dd906c741014baace4fea80464d93ea691/antt/kernels/judge/src/native.rs), `ADD` is operation 1; the census scopes its counter to `operate`. The data do **not** establish that each 18-word span is an UPDATE frame or that every addition has the same operand shape. The bounded cache is retained at its original charge and cannot be credited with fixing the remaining test.

## Engineering gate

Measure which addition operand triggers the nested `literal → force → execute(Elim)` and distinguish the exact constructor/method shape from unrelated eliminations. Only then test an iterative, metered fast path or evaluator continuation against plain-way/audit equivalence, neutral and incorrect-shape fallbacks, actual strict Windows/Linux fixtures and original resource/recovery gates. No unmetered host stack/heap substitute, fixture modification, relaxed cap or general proof claim.
