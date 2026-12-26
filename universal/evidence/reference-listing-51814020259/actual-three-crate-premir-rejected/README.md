# Pre-MIR checkpoint: capture boundary reached; exact comparison failed

[Run 51865106908](https://github.com/SmitVadodariya/rattle/actions/runs/51865106908) did not verify a restart. The capture job used the original stage0 input, pinned source `3237c1496bb7566637d2bacf51c67d8c984d4e56`, the same core/os/access dependencies and fixture, and the same options as the prior cold run. The frontend reached the requested boundary (63 syntax batches, four named modules, zero MIR), exited 0 in 546.75 s, and hit no resource bound. The subsequent exact comparison failed.

| Comparison | Result |
|---|---|
| All manifest paths | Same 843 paths; 840 complete entry records identical |
| Semantic entries | 747 of 748 exact; no absent or additional paths |
| One differing semantic entry | `src/Lib.antt`, mode 0644, 4,432 bytes in both runs, different SHA-256 |
| Other differences | Only `Syntax100_access.log` and `Syntax100_core.log` |
| Work bytes (cold / captured) | 363,079,757 / 363,079,761 |
| Cache / work at exit | 521,858,108 / 363,079,761 bytes |
| Transfer and resume | Checkpoint upload skipped; independent resume skipped |

The 30,715,325-byte compressed working snapshot was recorded on the runner, **not** transferred to GitHub. The sole uploaded artifact is the [original 47,003-byte failure receipt](https://github.com/SmitVadodariya/rattle/actions/runs/51865106908/artifacts/17879703347), archived unchanged in this folder. The adjacent independent comparison was recomputed from its complete manifest and the [original cold receipt](../actual-three-crate-prefix/original-prefix-size-receipt.zip), not from CI's conclusion. All ten capture and seventeen cold ZIP members passed CRC and both artifact and manifest SHA-256 digests matched. See `independent-comparison.json` for exact identities and differences.

**What is known:** the comparison retained `src/Lib.antt` as a semantic input and rejected differing bytes. In the [pinned module writer](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap/modules.sh), `define` appends module declarations, and `each` can schedule multiple processes. The run recorded JOBS=2. Emission order is a hypothesis, **not** a verified cause: neither pre-MIR receipt provides the two raw library files. Equal lengths do not demonstrate equal declarations or meaning.

**Bounded next investigation, not performed here:** retain raw `src/Lib.antt` in a diagnostic receipt **before** evaluating the unchanged exact gate, with the pinned source/options and capture-only scope. Secure a provenance-matching original library or separately labeled independent witness before classifying an order-only difference. Never sort, exclude, overwrite or otherwise normalize these bytes to pass this gate. No retry was launched; no assembly, target execution, full listing, or full theorem result is claimed.
