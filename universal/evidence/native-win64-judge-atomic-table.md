# Native Windows atomic Judge row-table compatibility gate

**Passed** [run 50734570001, job 156555877423](https://github.com/SmitVadodariya/rattle/actions/runs/50734570001/job/156555877423) on the GitHub-hosted Windows Server 2025 x64/MSVC runner, Rust 1.100.1. Windows reported AMD EPYC 9V74, four logical processors, and `HypervisorPresent=True`. This is native Windows execution inside a VM, not claimed to be bare metal. [Tested source](https://github.com/SmitVadodariya/rattle/tree/8742401533e36f666f7f78f917cf04371ae62abb/universal/tools/win64-judge-table).

**What is original:** the experiment checks Git blobs for `raw.rs` (82ede8ca...), `term.rs` (fc1372c4...), and `tests/door.rs` (2af57e02...). It compiles unmodified selected `Table`/atomic traits and constructor, `Rows` indexing, the publisher's `hold` and `publish`, and the Terms batch allocation, concurrent resizing and rehash body. The experiment builds a minimal shell holding the original types; the full interning/word or proof machinery is **not** linked. The adapter supplies only bounded private eager Windows commitment and final-owner release. It rejects an allocation larger than 16 MiB, zero length and overflow, without creating or handing out a slice. [Microsoft reserve/commit](https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-virtualalloc) and [release](https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-virtualfree) contracts are distinct from the raw Linux mapping behavior.

| Measured acceptance | Result |
| --- | --- |
| Input | 37,833 exact bytes of the pinned real upstream Judge wire-test source, SHA-256 `d4d568877124f6e6d2d636db294ca69f8df6476f7185719843c49fb0aee6a48c`. Used as opaque ordered bytes, not executed as wire protocol. |
| Publication | 8 native worker threads, 37,833 distinct rows and 3,440 repeated lookups; every repeated lookup returned the existing ID without invoking its maker. |
| Growth | 4 table generations, 8,192 → 65,536 rows, total reserved-or-taken credits 40,960; all 32 locked door handles pointed to the exact final shared object. |
| Last-owner semantics | A deliberately retained Arc continued seeing the previous committed allocation after growth, and `VirtualQuery` reported FREE only after dropping it. Final ownership showed the same behavior. All 4 allocations were released. |
| Independent byte verification | Workflow SHA-256 of rebuilt bytes exactly equaled original; no missing, duplicated or changed source data. |

[Native receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50734570001/artifacts/17409524207), 388 bytes, archive digest `sha256:3635a320ea1b25295c7a9fb09989fc237ed3d73963deee6ca189badac33fb2ef`. See [all remaining backend requirements](windows-judge-backend-inventory.md).

**Not established:** this projection is not a native trusted Judge, Windows-wide address/commit budget policy or unlimited term table, a safe live-borrow decommit path, a new-hand allocation failure during a frame, or any proof verdict. The 16 MiB bound is this experiment's boundary, not a proposed limit in production. No protected or trusted source, `main`, or upstream changed.
