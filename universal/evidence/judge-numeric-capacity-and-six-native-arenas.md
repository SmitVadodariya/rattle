# Judge numeric capacity, six native arenas, and unchanged Linux wire outcomes

All three jobs in [run 50736321275](https://github.com/SmitVadodariya/rattle/actions/runs/50736321275) passed on [experimental source 8f584607](https://github.com/SmitVadodariya/rattle/commit/8f5846076cb44cf422f5b983b2b6309aa5936ca9). `main` and upstream are unchanged. The Windows opt-in still refuses to start a trusted Judge Session; this is not a native checker port or compiler proof.

## Implementation scope

`Room::len` directly returns its logical `mask + 1`; the eight capacity-only expressions in [the production-shaped Machine source](https://github.com/SmitVadodariya/rattle/blob/8f5846076cb44cf422f5b983b2b6309aa5936ca9/antt/kernels/judge/src/machine.rs) no longer create full `Cell<u64>` slices to obtain that number. All prior real reads/writes/borrows are unchanged. The heap's original marker index and exact value were mechanically factored into `initial_heap_marker`; on Linux the caller still performs the same `heap.at(...).set(...)` after creating the machine storage. The experimental Windows owner's separate `capacity_cells()` is also independent of page commitment.

## Measured results

| CI lane | Evidence |
| --- | --- |
| [Linux byte vs original baseline](https://github.com/SmitVadodariya/rattle/actions/runs/50736321275/job/156561284302) | Directly compared all four actual full wire transcript records: two accepted and two distinct `TypeMismatch` requests. Input bytes, reply bytes (including costs) and connection return values were identical, not only verdict classes. Both records SHA-256 `48f76a65e40c3d60e360d906d6504469b2406e49c93cddc398ee5dabb0431fcd`. The separately injected candidate pending-reply cleanup failure matched the established retraction/close contract, and a new Door in the same Session accepted the next frame. Healthy Door reuse passed separately. Test observations were in disposable worktrees. |
| [Original Linux Judge regression suites](https://github.com/SmitVadodariya/rattle/actions/runs/50736321275/job/156561284748) | **88 passed**, 0 failed, 0 ignored. This is the normal `antt-judge` suite, not the full compiler proof. |
| [Native Windows six-arena startup geometry](https://github.com/SmitVadodariya/rattle/actions/runs/50736321275/job/156561284530) | Win64/MSVC in a Windows Server 2025 VM. Compiled the actual `Memory::new` shape/size logic and factored marker, with the checked native owner substituted solely in the harness. Six distinct reservations began in measured `MEM_RESERVE` with logical cells `[524288, 262144, 131072, 65536, 65536, 65536]`; all allowed numeric capacity discovery but disallowed data borrows. The terminal heap Window returned neither at reservation nor with only a prefix prepared. After preparing 4,718,592 bytes, setting index 524,286 to `0007fff00007fffe` and reading it with original `Room::at` matched exactly. The other five accepted bounded prepared prefixes, rejected terminal borrows crossing uncommitted tails, and all six owners were fully released. |

- [native-six-arenas-capacity-receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50736321275/artifacts/17411000246) (441 bytes, `sha256:5b256fe29f8cfe6a01078ad43b82c6d98c4d600777a91bdfe400627029f44d3e`).
- [linux-judge-regression-receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50736321275/artifacts/17410324358) (2649 bytes, `sha256:6033b5f3298bfb778d413203caecfc9ca4834ce00462a44dfcd09f8429f8cdf4`).
- [linux-byte-capacity-parity-receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50736321275/artifacts/17410167818) (1492 bytes, `sha256:e02a04eb2acde6aeacf2e22b94d274203b19d2f7e6e65c60886383727350c629`).

## Precise remaining gate

Native scoped readiness is still not wired into `Machine`. This experiment proves the minimum startup geometry and actual sentinel, not all dynamically reached ranges or production commit policy. The next reviewable change is to split the remaining `all()[a..b]` users into capacity-only, bounded span reads/writes, and retirement/zeroing at verified owner boundaries. Choose one first actual access class and pass a prepared native window to it without changing address, masks, output bytes, or logical Meter behavior; do not send a full `Room` into partially committed memory. [Original reset construction](https://github.com/SmitVadodariya/rattle/blob/557f642fbc6eef1b9487b50ba9ad5add2414252c/antt/kernels/judge/src/machine.rs#L440-L470) is still not a legal Windows decommit plan. Preserve the separate healthy and pending-failure wire outcomes from this receipt.
