# Genuine smaller ordinary fixture checkpoint: PASS

[Native Linux run 51854838413](https://github.com/SmitVadodariya/rattle/actions/runs/51854838413) used the original full control artifact as input, not a new clean compilation. It derived and restored the subset on a separate runner, retaining the complete generated source tree and precisely seven root records, without any change to original formal flags. Original Target/Compiled gates, all 13 pieces, join, and last skipped/uncompiled gates passed; 22/22 semantic files and final executable matched earlier uninterrupted original exactly. Executable was not invoked. Full compiler theorem NOT TESTED.

| Measure | Full core fixture | Exact reduced fixture | Reduction |
|---|---:|---:|---:|
| Checkpoint member paths | 3,064 | 1,298 | 57.64% |
| Raw bytes | 431,877,353 | 170,543,662 | 60.51% |
| gzip checkpoint bytes | 36,694,769 | 15,457,430 | 57.88% |

Exact retained root names: `antt-project.json`, `Count`, `Layout`, `items`, `skipped`, `statics`, `stubs`; all generated `src/` preserved. The original check logs are separately retained by the comparator. Removed paths are recorded in `sizing.json`; no claim that arbitrary source subsets are sufficient.

Original CI sizing/verification [artifact 17875348572](https://github.com/SmitVadodariya/rattle/actions/runs/51854838413/artifacts/17875348572) is archived unchanged in Git, 213,395 B, SHA-256 `9f0db4572c4979057b70bb75c75df66aed5ee54bcdeb574bf4b548d06c4dfae3`. Original derived checkpoint [artifact 17876055200](https://github.com/SmitVadodariya/rattle/actions/runs/51854838413/artifacts/17876055200) 15,481,402 B SHA-256 `1e274e6bc9d6a21606765e491e863befbca77f3e41aa6ab58cd757a08376baf8`, also durably retained independently outside Git. Independent verification of every member of both ZIPs (41 and 4 CRCs), all 1,298 derived tar paths/modes and each of its 1,297 regular file SHA-256s, exact receipt/embedded manifest equality, all 24 complete output file hashes and 22 exact semantic matches. The raw derived gzip hash is `3eb106222c634ee22aae9d26e16d10f4742db1068f7a0fefbe5749b908f74d99`; full gzip hash is `d26a192921efe4806241f7073c09c99137e1390e2797c1fbe465fab9af73fc4b`.

A core fixture reduction does not establish the 79-crate listing's total footprint; even its original 2,710 intermediate MIR modules do not determine compressed size. Next independent probe uses the first three genuine listing dependency crates (`core`, `os`, `access`) and their exact pinned source/order, stopping **before** assembly; it measures actual prefixes under the existing free limits. No paid runs, full listing retry or promotion.
