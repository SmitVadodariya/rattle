# Windows Judge: remaining native backend API inventory

Source is pinned at tracked kernel tree `e6ee4d536eba56f0057be1c18032d67782f55e04`, [raw.rs blob `82ede8ca0d5a68c4d1ff4817ff4511052cad45fd`](https://github.com/SmitVadodariya/rattle/blob/557f642fbc6eef1b9487b50ba9ad5add2414252c/antt/kernels/judge/src/raw.rs), not the already working Windows evaluator. [Native MSVC job 156179924285](https://github.com/SmitVadodariya/rattle/actions/runs/50615079052/job/156179924285) built and ran the evaluator tests but emitted **21 errors from the trusted Judge crate**. Counts below are compiler diagnostics, not distinct API contracts.

| Role | Diagnostics | Exact source boundary | What a port must establish |
| --- | ---: | --- | --- |
| Address-space policy | 4 | `RLIMIT_AS`, `RLIMIT_DATA`, `rlimit`, `getrlimit` at lines 48–54 | Explicit target policy for reservation limits, effective committed-memory budget, and accurate concurrent owner accounting. Windows process/Job commit and Windows virtual address capacity are different quantities; neither substitutes blindly for the Linux minimum. |
| Mapping and protection | 9 | Unix flags/protection, `mmap`, failure sentinels and wrong-address cleanup at lines 94–112 | Separate owned reservation, required commit-before-borrow and exact placement. The shared word-store experiment uses one dedicated reservation; native Windows has no accepted Judge-wide equivalent. |
| Page geometry | 2 | `sysconf(_SC_PAGESIZE)` at line 117 | Native page size and separate allocation granularity; checked ranges including the original 65,536-cell borrow and partial neighbors. |
| Advice and reclamation | 3 | `MADV_FREE` / `madvise` at lines 463, 466, 476 | Discarding/restoring pages, advisory prefetch, mandatory commit, and zeroing while borrowed are not the same operation. In particular a Windows decommitted page cannot satisfy an existing accessible Rust reference. |
| Destroy owned mappings | 3 | `munmap` at lines 382, 502, 536 | Track the original reservation base and release only from its final owner. Tables, shared `Words` and local `Cells` have different lifetime/retirement contracts. |

### Existing hard evidence

- [Original shared Words + native Windows allocation](native-win64-shared-words.md) exercises native stable growth, exact input preservation, actual cap refusal, and bounded recovery. It does not handle arrays borrowed by `Machine`.
- [Real Linux completed-frame whole-hand retirement](linux-completed-owner-retirement.md) exercises both Terms reservation accounts and same-connection follow-up after healthy retirement. It does not replace acknowledgement/cleanup inside `Door::exchange`.
- [Prior native memory prerequisite](https://github.com/SmitVadodariya/rattle/blob/62b8e16263aedc940f02dfa250510c1bfa5d544e/universal/evidence/windows-judge-memory-contract.md) demonstrates real decommit/quota semantics only on quiescent owned regions, never through the Judge's live references or proof rules.

### Remaining production gate

Define which phase owns the per-frame workspace and what has definitely completed: accepted typed result, output framing, admission publication, and instruction that retires or returns the hand to pool. At that exact boundary, a failed cleanup must not replace a completed verdict with a kernel-wide failure, nor allow an incomplete frame to appear complete. Both shared accounting records must hang off the same Session until handed off or reclaimed, without changing charges for published entries. This does not yet define the production API or support a native verdict. The test plan needs allocation failure *before exposure*, native owned retirement *after completed output*, refill without an overlapping owner, same-connection positive and unchanged rejection results, and isolated checked spans for all arenas. Do not disable platform protections, leave inaccessible slices, turn off original tests, or claim native Judge parity from a source projection.
