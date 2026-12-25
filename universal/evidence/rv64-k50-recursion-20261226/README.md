# Physical RV64: original K50 bounded non-tail recursive scalar closure

This independent physical gate reuses the existing exact official original K50 source/compiler archive at [90cbeca1](https://github.com/SmitVadodariya/rattle/tree/90cbeca1a334482e697981acd9355ad595e77cf0/universal/research/k50/evidence/native.zip), SHA-256 7d4b2154b8933a50c607b5be162cf546f2e97753178c9262b1bfc843102a6fca. No duplicate original producer. Independent Wasm K51 verification of these same sources remains at [e0682b2e](https://github.com/SmitVadodariya/rattle/tree/e0682b2eae7e06bb1ef24963d72f90d2649c196f/universal/research/k51/evidence). The original source-only typed packets remain explicitly unapproved for arbitrary target support. The native experiment admits only the exact selected recursive body and five real original source roots.

The genuine helper `recfold::sum(u8,u16)->u16` contains exact typed zero-rank base, positive rank decrement by one, same bias, non-tail recursive self-call and checked unsigned addition on unwind. The new physical RV64 lowerer checks all 27 original helper packet rows and their structural rank witness, rejecting altered decrement, rank, bias, self target, return or postcall arithmetic. Source root is compiled from typed control and scalar records, not replaced with expected output or a C leaf harness. The helper uses actual recursive native calls. Runtime checks maintain a bounded stack of real active rank/bias values: depth at most 256, each recursive rank exactly one lower than parent, invariant bias retained, identical matching frame on return, root back at zero live frames after each completed call. Checked arithmetic and casts computed in wider type and rejected before narrowing. Separate observer images record actual entry rank/bias/depth, completed self versus driver edges, loop headers/exit and actual fault frame depth. Machine disassembly verifies real non-tail recursive self-call. Physical source coverage is bounded, not general recursion or proof.

| Original source | Original native x64 | Actual official interpreter | New physical checked target |
| --- | ---: | --- | --- |
| exact | 61 | returns 61 | returns 61 |
| wrong_first | 4 | returns 4 | returns 4 |
| wrong_tail | 8 | returns 8 | returns 8 |
| overflow_max | 41 | Overflow at recfold::sum [2,4], main [1] | SIGILL, computed 65536, active rank255/bias32896/depth1 |
| overflow_inner | 43 | Overflow at recfold::sum [2,4], recursive caller [2,2], main [1] | SIGILL, computed65536, active rank1/bias65535/depth2 |

Original fault native parity remains FAIL_OR_UNPROVEN: original unproved x64 returns normally 41/43, interpreter faults. Fault inputs are outside native IsSafe safety theorem. New physical RV64 checked-target behavior matches interpreter fault class and actual typed fault path/depth, not original native bytes or OS mechanism; target raw guard diagnostic separately recorded. Valid roots preserve native and interpreter exact original empty streams/status.

Actual observer edge counts:

| Source | Completed self edges | Completed root edges | Maximum live frames | Active frames on fault |
| --- | ---: | ---: | ---: | ---: |
| exact | 6316 | 194 | 256 | none |
| wrong_first | 0 | 1 | 1 | none |
| wrong_tail | 6316 | 194 | 256 | none |
| overflow_max | 255 | 0 | 256 | 1 |
| overflow_inner | 1 | 0 | 3 | 2 |

Ten physical ELF images represent five genuine original sources × primary/observer images. All raw observer bytes compared to independent explicit mathematical rank and unwind enumeration (not replayed expected output). 11 malformed helper packet variants, 11 root mutation classes per each valid root, and 6 per each invalid root refused. Actual machine disassembly retains precisely five root direct calls in all valid images (one in fault roots) and one direct recursive self-call in every helper. 

## Exact receipts

- Pinned candidate [e74d157d](https://github.com/SmitVadodariya/rattle-rv64-native-check/tree/e74d157d1fd8c207a3d6c295feeebe9a03bfe0d8/rv64-k50-recursion) and native cross/physical [51842833348](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51842833348).
- Unmodified `k50-recursion-cross.zip` and `k50-recursion-physical.zip`, nested exact `original-k50.zip` 137 original members/135 original manifest entries. Source, packed MIR, actual typed rows, original native/interpreter outputs, generated recursive code, target machine headers/disassembly, exact compiled ELF bytes, board identity and raw trace results retained.
- `verify.py` independently audits container integrity, complete manifests, exact source and original native/interpreter status, actual target machine/ELF hashes, dynamic frame/edge traces and checked fault diagnostics. Use CROSS_SHA and PHYSICAL_SHA in readback.json. No archived executable need be run. Main unchanged.

This supports the selected ranked finite scalar self-call closure on actual physical RV64. It is not a general recursion or borrowing/lifetime port, compiler self-host, arbitrary native ABI, or formal proof. More complex storage/aggregate and ownership admission are independent subsequent gates.

## Final archive verification

Both cross and native jobs completed successfully. Independent receipt audit returned success against 176 cross manifest entries and 135 original manifest entries, all exact physical ELF hashes, ten raw execution outcomes and every observer event. ZIP SHA-256: cross `4add8a7d6ab10ce6ec388f19a519cbbdb60eeb7236700f861ab56d3834d41364`; physical `d8b06cf2c590a84e024476fcabfb1cbad73e6d99e972eab63e9b864e877af3e7`. Physical runner identified Scaleway EM-RV1-C4M16S128-A, T-Head TH1520, Linux riscv64 5.10.113-scw1 (not QEMU). `PENDING.md`, `CROSS-CHECKPOINT.md`, and `PHYSICAL-CI.md` remain preserved historical checkpoints.
