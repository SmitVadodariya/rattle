# Native Windows Judge: remaining cases

**Production/release gate: not passed.** This review branch starts at the consolidated Windows candidate `fc205b02164ec9da293ab3cbd4064cf3781865ff`; it is not a full compiler proof. No change to main, caller budgets, global 256 MiB backing guard, or maximum Hand heap of 8,388,608 words.

## Results reproduced before the allocation change

[Original consolidated Windows run 51153128300](https://github.com/SmitVadodariya/rattle/actions/runs/51153128300) and [paired observation run 51229597234](https://github.com/SmitVadodariya/rattle/actions/runs/51229597234). The latter is a real Windows Server x64/MSVC runner and a separate native Linux x64 runner. Before any diagnostic overlay, the same original assertions gave **30 passed / 2 failed on Windows; 32 passed on Linux**. No tests in the 32-case binary were excluded. This is not the complete repository test suite. In the consolidated workflow the Unix `ulimit`, sparse Linux reserve and 200 simultaneous admissions checks are *not* native Windows evidence; Agda translator tests are filtered.

The separate diagnostic reran both whole test functions on each platform and archived every generated source, input frame, returned bytes, and Boolean Door status, including failures. The source file containing the expectations has SHA-256 `70c1e1af0a2a3e089c54ad214e3f9d6cf2c46bcdd05117dd8c87325fe6cf8462`. The diagnostic overlay is recorded as a diff in each ZIP. Input comparisons are byte-for-byte, not just symbol names. Costs, reads and timings are informative; not all bytes in a valid resource-metered response need agree.

| Original test | Input frame comparison | What Windows returned | What native Linux returned |
|---|---|---|---|
| `shared::arguments_that_apply_the_hypothesis` | 15 of 15 identical | Last claim: 3/7 (memory limit) | 0 (yes) |
| `the_length_of_each_tail_of_a_long_list_is_found_once` | All 31 frames reached on Windows identical | Last two: 3/7, 3/7 | 0 (yes), 2 (no) |

Linux completed the other two Tails scenarios (93 frames total). Windows stopped on the first assertion as designed; the other 62 requests were **not** tested on Windows and are not counted as agreement. Three verdict differences are not incorrect proof acceptances.

Both Windows failures reached the 8,388,608-word Hand ceiling with 147,718,144 bytes still available in the process's *managed backing ledger*, not necessarily OS commit. For the hypothesis case native Linux completed at 17,236,648 heap words; for the first Tails scenario it reached 20,531,293 heap words and an absolute stack index of 9,602,477. The stack index includes the preallocated context region: do not present it as all live stack cells or add these numbers to estimate a Windows process's committed memory.

## Exact portable archive

All three original GitHub Actions ZIPs and the independently generated [frame comparison](evidence/comparison.json) are committed in [evidence/](evidence/). The downloaded hashes matched GitHub's artifact digests. `compare.py` also rechecks the entire SHA256SUMS inventory in the paired ZIPs, checks fixture identity, and reports per-frame class divergences. It needs only Python 3.

```sh
cd universal/validation/win64-remaining
python compare.py evidence/51229597234-linux.zip evidence/51229597234-windows.zip
```

| Original ZIP | SHA-256 |
|---|---|
| 51153128300-windows.zip | e2651cf22e08f67bcaa5fdf4c18838a4fcaf9fad84442057161454b93d15c6c6 |
| 51229597234-linux.zip | 14f58fc6bcbc9f51bb83533d79e063b93952058a7bfcb8eec08a5d05fdec5cee |
| 51229597234-windows.zip | 07249ec089acbe3c30928d11ebdab95ce0987d49ce9d789515bac8c48d7ced88 |

## Next change and its gates

1. Stop eagerly backing a near lookup table sized for far-table work it never performs. The near table grows only to 14 bits, at which point its rows transfer into far. Preserve a 65,536-cell logical room, the fallback vacancy, 16-row prefetch and existing trailing Window. Far/hot table and heap geometry, proof checks, limits and negative expectations remain unchanged. The expected backing saving on an eight-million-word Windows Hand is 7,864,320 bytes. The Windows resource test must measure that, not infer success from calculation. This change alone does not expand the logical heap or demonstrate a fix to either failed case.
2. Exercise **ordinary public** `Kernel::open` under real Win32 Job refusal and recovery, not just the earlier private fixture constructor. Attempt 200 public sessions while owners remain live and verify an admitted Door still works during refusal, exact memory-limit wire replies, a previously refused Door stays refused, later admission recovers and all backing retires. Count admissions and refusals; never describe this as 200 simultaneous successful Windows sessions.
3. Keep the original corpus as release authority. A third job separately tries the upstream `antt_lower_at_once` policy on only the two unchanged examples, under the same Windows guards. Its result is experimental even if it passes. Do not ship a new evaluator mode on the strength of two examples.
4. If both failures persist, use the recorded Linux peaks and exact input streams to evaluate working-set reductions (representation or evaluation order). Require the unchanged 32 cases, cross-platform positive/negative outcomes, public refusal/recovery and resource ceilings before claiming semantic parity. The separate large formal proof still needs exact proof inputs and sufficient RAM for a single process.


## Measured resource-change results, 23 December

On [run 51231777799](https://github.com/SmitVadodariya/rattle/actions/runs/51231777799) Windows physically charged **108,527,616 bytes** for the test allocation, saving exactly **7,864,320 bytes (7.5 MiB)** compared with the previous geometry. The buffer sentinel and return of the ledger to baseline passed. The public (non-fixture) kernel on Windows refused at a 6,066,176-byte process Job limit with the exact nine-byte unavailable response; after the test raised **only its disposable Job cap** to 106,729,472 bytes, a fresh ordinary kernel returned a successful proof response. Existing fixture refusal/recovery and the same-Hand recovery tests passed as separate invocations.

The new 200-attempt pressure client failed its shared exchange assertion without logging a phase. Its retained-Door replay was invalid: it encoded the already-announced level 0 as if the Door were new. Under the protocol the level payload is present only on first use. A portable regression confirms both valid transactions and deliberately submits the incomplete known-level frame on a fresh Door as a negative control. The replacement run, rather than the failed harness, is the source of the concurrency verdict. The original protocol error was not an acceptance verdict from the resource guard.

The alternative eager-lowering policy was independently tried on Windows on both known incomplete cases and neither passed. This experiment is not part of the release and is not relaunched on every documentation update. The underlying semantic issue remains open. The native Linux full corpus still passed; the original Windows full corpus still failed the same two tests.


[Native admission/recovery, remaining frame differences, and bounded unrolling experiment](recompute-checkpoint.md).
