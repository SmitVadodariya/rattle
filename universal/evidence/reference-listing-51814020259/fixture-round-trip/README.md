# Actual independent fixture checkpoint: PASS

[Both standard Linux jobs](https://github.com/SmitVadodariya/rattle/actions/runs/51852063164) completed successfully. Source `3237c1496bb7566637d2bacf51c67d8c984d4e56`; harness `40818ec8489d792e67a40d3e228d8ffdba97485a`. Ordinary pinned upstream `constant_calls_core.rt` uses only core. No target was executed.

| Check | Result |
|---|---|
| Fresh uninterrupted compiler control | 61 syntax batches, 543 MIR batches, 13 pieces, exit 0, 1105.91s |
| Actual pre-piece snapshot size | 3,064 paths, **431,877,353 raw bytes** |
| Cross-runner restore | SHA-256, all stage0 inputs, full snapshot manifest, regenerated import mounts, source/options and original allowlists checked |
| Target and Compiled proof / Count recheck | exit 0, 54.02s |
| Disjoint piece partitions | 6 + 7, exit 0, 6.03s + 7.97s |
| Byte join and last upstream gates | exit 0, 0.05s and 21.82s |
| Exact comparison | **13/13 pieces, 22/22 semantic files including executable**, identical bytes; timing/cache-dependent target/proof logs retained separately |
| Executable digest | `9487da02a56ba3a545b6c80234b775bdbf0edac30989b7fa476058e3a7e3fb9d` |

Original control artifact [17875725353](https://github.com/SmitVadodariya/rattle/actions/runs/51852063164/artifacts/17875725353): **36,867,583 bytes**, SHA-256 `8fecb18c16b89917b775e01282f89628fcbdcda9d225043cdcd428c2caec7a5d`, expires 2027-01-01 21:59:59 UTC. The separate runner downloaded and checked this exact archive; it was not copied into Git because the external materializer has a documented 32-MiB limit. Do not claim a second local readback of this large ZIP. Same artifact hash is observed on the control-upload and restore-download logs.

The original restored comparison artifact [17874742663](https://github.com/SmitVadodariya/rattle/actions/runs/51852063164/artifacts/17874742663) is stored byte-for-byte in this directory: 146,422 bytes, SHA-256 `32afd5f1b6a9ae4bfa7c9bbb6a75b12dee2bdfd9cda61b9d8624f9c33886faff`. Independent local CRC verification of all 36 zip members, SHA-256 of all 24 complete output files, and first-partition manifest all passed. The original `comparison.json` is adjacent for review.

**Next boundary test:** reduce the retained input set by preserving the full generated `src` tree, exact project config and explicit retained layout/stub/skip control data; compare the trimmed restore against the original completed control without relaxing any gates. Measure actual bytes and compression. A core-only checkpoint of 432 MB cannot establish that the full 79-crate listing fits free transfer/runner caps. No full listing rerun and no formal compiler theorem.
