# Native AArch64: authentic mixed-width branch route and explicit zero-extension ABI control

[Native job 160266165275](https://github.com/SmitVadodariya/rattle/actions/runs/51839321636/job/160266165275) on isolated commit [52d05862](https://github.com/SmitVadodariya/rattle/tree/52d058627114b68abbcf5b55bfc41f9d6d79795f/universal/ports/arm64/mixed-width-route). The genuine same repaired original producer [51838320752](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51838320752) is pinned via prior [RV64 source/board archive](../rv64-mixed-width-route-20261226/). No duplicate original producer or RV machine code. The original failed reader was preserved and independently checked: [first producer receipt](../rv64-mixed-width-route-20261226/FIRST-FAILURE.md), exact 35-member original ZIP, terminal status 2. Repaired original reader accepted only the precise U32→U64 unsigned widening. We regenerated 24 authentic source-specific C function bodies from the genuine original compiler typed packets and compared exact bytes; verified 66 original source, MIR, typed packet, x64 ELF and oracle inputs and original readonly File static/disassembly reference.

Six actual primary freestanding AArch64 roots and six separate observer ELFs:

| Typed tag/branch | Actual original root outcome |
|---|---|
| 0 checked add success | 81 |
| 0 checked add overflow | Genuine SIGILL and exact original x64 source report |
| 1 checked subtract success | 83 |
| 1 checked subtract underflow | Genuine SIGILL and exact original x64 source report |
| 2 unsigned fallback | 85 |
| 255 unsigned fallback | 86 |

All 12 actual root/observer outcomes and native traces matched freshly compiled x64 and archived original official x64/interpreter; actual disassembly includes the selected source root, route, both candidate helper call sites, checked overflow reporting, enter/leave and real no-CRT startup. Observer traces show actual tag and narrow parameter at selected function, with no helper on fallback. 16 distinct typed rejection classes tested on each of six source roots (96 rejection observations).

**Additional independent ABI control:** one supplementary native AArch64 ELF uses the unchanged regenerated addok route and two checked helper C bodies. Test-only assembly bridge directly forwards full x0/x1/x2 registers with upper-bit noise; it does not mask or truncate x1/x2. Independent oracle takes low 32 bits of b and low 8 bits of tag, then performs arbitrary-precision checked u64 arithmetic. All **160 dynamic control executions** matched fresh x64 logical-width casts byte-for-byte (80 pairs of canonical and deliberately dirty upper bits), producing 144 exact normal u64 results and 16 genuine checked overflow/underflow SIGILL. Native bridge disassembly verifies actual untouched argument registers. This separates runtime ABI width correctness from six constant source roots, and the supplemental C parser is only a test seam, not part of freestanding original source lowering. Native probe ELF SHA-256 8d55c764860052dbc655c75b5f65ec1a447d1700ba2cdaa1ea476f5c06bc5821.

Native artifact [17869114505](https://github.com/SmitVadodariya/rattle/actions/runs/51839321636/artifacts/17869114505): native.zip, 358,985 bytes SHA-256 92d7178d31c1fcc571e17cb39a9329f8230e481a168b6a69f15414bb59189986 (306 members / 305 manifest files). Fresh actual local x64: fresh-x64.zip, 359,608 bytes SHA-256 9050c3484ac3da12bf95bfb9c815ef8c2e997b2b2d623e6d56f7032f6bc91539 (330 members / 329 manifest files). Both include source, real machine code, raw or hex-exact output/signal receipts, observer trace, compiler commands and complete input/output hashes. Independent readback:
```sh
python3 independent_readback.py native.zip fresh-x64.zip ../rv64-mixed-width-route-20261226/route-cross.zip ../rv64-native-panic-20261225/cross-exact.zip ../rv64-mixed-width-route-20261226/first-producer-failure.zip
```
No stored binary executes during readback. Original typed transport label RV64-LP64D remains pinned, not a general ARM64 target exporter. This is a bounded original source mixed-width route/checked arithmetic proof-of-execution and a dynamic ABI control; neither a complete compiler backend nor formal theorem. Next distinct requirement is genuine typed loop/back-edge with structured exit. Keep all prior native source and evidence branches; no main edits.
