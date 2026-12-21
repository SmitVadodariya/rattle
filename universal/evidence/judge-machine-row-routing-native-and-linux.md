# Machine table row routing, scoped header reads, and opaque native slots

All jobs in [run 50739805498](https://github.com/SmitVadodariya/rattle/actions/runs/50739805498) passed at [experimental source cb974d21](https://github.com/SmitVadodariya/rattle/commit/cb974d2174d10b871db219bdc1f6e507fc801c35). This is a measured original-policy adapter, not a completed native Judge. Native Session startup remains deliberately refused. No main/upstream changes.

## Actual policy and memory assumption changed

The real tracked Machine and the experimental native adapter call the **same original probing and near/hot/far dispatch**. The shared code keeps the 256-slot masked probe order; new/unlisted lookup is near-only; old listed lookup tries hot, near, then far; a far hit promotes into the original hot vacancy; a miss returns the near vacancy. The actual Linux Machine retains the original hot full-table grow/clear branch and met counter. No native bucket substitute is used for this tested route.

Original `Room::at` constructs a **65,536-Cell, 524,288-byte Window** even when a caller reads only the row or header. For the selected `Machine::find/is` paths, the tracked Linux source now borrows one **8-byte row** and, only after the row hint matched, one **8-byte header**. Payload reads remain bounded. Native `MEM_RESERVE` for the unrelated tail makes the old whole-window request fail on the measured object while the scoped header and payload succeed. Other Machine users of `Room::at` are unchanged.

A native table slot couples its actual numeric row in Windows committed memory with an opaque live capability stored alongside the slot. Offset bits alone do not identify an owner or generation. Before asking the heap for header or payload, lookup rejects an unpaired nonzero row, the wrong owner, a retired generation, or an inconsistent slot offset. Reading a cold actual table row is a typed refusal, not a reason to search another table. The optional native adapter contains only a committed-prefix table implementation and declines promotion at the first unported resize threshold.

## Receipts

| Gate | Measured |
| --- | --- |
| [Native Windows Server 2025 x64 MSVC VM](https://github.com/SmitVadodariya/rattle/actions/runs/50739805498/job/156572127588) | With real 10-bit tables (1,024 8-byte logical rows), verified near-only new and unlisted requests, hot-only old hit, old fallback to near, exact far→hot promotion, and an all-miss case where the near and far vacancies differed and the original near vacancy won. Actual MEM_RESERVE in the chosen hot table page refused with no fallback. Unpaired, foreign and retired capabilities each refused before touching inaccessible header memory. A controlled threshold check refused before changing the destination slot. All **37,833 bytes** of the genuine Judge wire-test source retrieved through the hit matched SHA-256 `d4d568877124f6e6d2d636db294ca69f8df6476f7185719843c49fb0aee6a48c`. |
| [Original Linux Judge release suite](https://github.com/SmitVadodariya/rattle/actions/runs/50739805498/job/156572127562) | **88 passed; 0 failed or ignored.** |
| [Exact Linux old/new wire and separate error controls](https://github.com/SmitVadodariya/rattle/actions/runs/50739805498/job/156572127287) | Four actual transcripts matched byte-for-byte including costs, SHA-256 `48f76a65e40c3d60e360d906d6504469b2406e49c93cddc398ee5dabb0431fcd`. Original pending-reply retraction and Door closure under injected cleanup failure still held; a distinct Door in the same Session accepted the next valid frame. Healthy same-Door reuse separately passed. |

- [linux-machine-row-routing-regressions-receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50739805498/artifacts/17411816925) (2960 bytes, `sha256:22fefa815f077664f99b2bb46b39064c5c4fd83745db1808674307b5bb8fc64b`).
- [windows-machine-row-routing-receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50739805498/artifacts/17411473535) (517 bytes, `sha256:024077d696e0687c3d0531126b2e911ae19ad10eb10686b44c394e4385a1fa14`).
- [linux-machine-row-routing-byte-parity-receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50739805498/artifacts/17411368076) (1791 bytes, `sha256:3bd370af47451eb65f24614635c010b7bfe609d8d87b032ec8401794c4409efe`).

**Exact remaining blocker:** the bounded adapter intentionally has no native grow/clear or full `Machine::pass_on_rows`/far retention cycle. The tracked Linux migration currently iterates present rows with `all()` and writes/grows around full-size Room views. A production port needs a separately reviewed lifecycle that carries live slot capabilities through actual checked rehash/migration and retires old owners only after their readers are gone. It also still needs the earlier startup budget and whole Machine lifetime changes. This experiment did not activate native acceptance or claim portability for general proof inputs.
