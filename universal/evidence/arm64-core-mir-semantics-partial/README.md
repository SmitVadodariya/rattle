# Native semantic execution: four completed cases and three bounded failures

On both real Linux hosts, the upstream Rattle denotation and plain-memory evaluator produced the same exact four outcomes from the **original typed MIR**. These are original [ARM64](https://github.com/SmitVadodariya/rattle/actions/runs/50861172929/job/156983158805) and [x86-64](https://github.com/SmitVadodariya/rattle/actions/runs/50861172929/job/156983158162) outputs at launch commit `37cf4ba73995711705e873cb3c281a0349fb053c`. They were independently read back unchanged. All four case processes exited 0.

| Actual case | Output | Scope |
| --- | --- | --- |
| Imported entry | 19 | 1 call, 2 allocations and releases, 2 loads and stores, no live storage |
| Imported helper at upper u8 | 255 | 0 calls, 1 allocation and release, 1 load and store, no live storage |
| Absent function | fault | Expected control, not a successful program return |
| Zero fuel | fuel-exhausted | Expected control, not a successful program return |

The branch entry and the two direct branch paths all stopped at the evaluator's **5 GiB value store cap** with process status **3**, no printed value, and explicit `ResourceLimit` diagnostic. They were neither incorrect values nor passed cases. The enclosing job exited 1 and equality gate skipped. The follow-on attempt raises only those three cases to a bounded **10 GiB** value allowance and does **not** run the other four again.

Both raw ZIPs include exact source/MIR terms, independent expected values and original per-case stdout/stderr, exit, timed command, peak memory and platform. ARM64 file: Actions ID 17463579094, 17,819 bytes, SHA-256 `5c960cfadc606f88dd926ca71681e0e5a5cc1713f09a4edf5bff4656596a8183`. x86-64: Actions ID 17462698721, 17,837 bytes, SHA-256 `fc073ccf978be894dc68898093bc4a5760cf70b11c391dc8580bd285825b47c4`.

This is execution of one single-thread semantic model with the original x86_64 target assumptions on actual ARM64 and x86-64 hosts. It neither executes generated target binaries nor establishes an ARM64 backend or a formal compiler proof.
