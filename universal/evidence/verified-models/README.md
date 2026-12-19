# Verification evidence

These original GitHub Actions ZIPs are pinned in Git to survive Actions retention. Run `python3 universal/evidence/verified-models/verify.py` from the checkout. The script verifies the downloaded records without executing archive contents. For a new execution use the exact commit and workflow in the table. The inventory records each source revision, run, artifact ID and observed SHA-256. Compare it against a trusted commit.

| Check | Workflow | Result |
|---|---|---|
| [Scalar run](https://github.com/SmitVadodariya/rattle/actions/runs/50476846668) | [AnTT](https://github.com/SmitVadodariya/rattle/blob/6809619c9927a433d93cc445848c53afc8340d82/.github/workflows/independent-scalar-proof.yml) | Four declarations accepted from an empty cache. Both kernels rechecked 18 modules. The printed scalar32 statement uses native naturals and reports no axioms. Removing the square term failed at a=0, b=1. |
| [Memory run](https://github.com/SmitVadodariya/rattle/actions/runs/50477072557) | [herd7](https://github.com/SmitVadodariya/rattle/blob/5e1c6d754d3a39f8189ba5ce7e2dd80f7c4ad42d/.github/workflows/independent-memory.yml) | All 8 final-state sets matched model 034. All 8 inverted verdicts were rejected. The archive includes the exact tests and 44 member hashes. |
| [Extended proof](https://github.com/SmitVadodariya/rattle/actions/runs/50477345094) | [AnTT](https://github.com/SmitVadodariya/rattle/blob/9e2eb638abd580bdbf457282661bbc7f0472e359/.github/workflows/independent-scalar-proof.yml) | 13 declarations passed. Each statement is printed and checked by both kernels with no allowed axioms. |

The executable check of the [proof source](../../proofs/scalar/src/Lib.antt) covers six arithmetic facts and seven local vector-loop facts. The widened formula wraps both products and their sum at 64 bits before narrowing. The proof therefore covers overflow of the intermediate sum. The loop facts assume a positive active length that fits the remaining work. They reason over natural numbers, so instruction semantics, allocation, pointer overflow and the actual value returned by hardware remain separate checks.

Run `python3 universal/evidence/verified-models/test_verify.py` for the negative controls. These exercise 13 altered records across the three archives, including a changed verdict with a recomputed member digest.

The memory test uses the [herdtools7 7.58 source digest](https://opam.ocaml.org/packages/herdtools7/herdtools7.7.58/). It maps each 034 assembly fragment to a two-thread message-passing test with distinct data and flag locations initially zero. The writer stores 1 to data then flag. The reader reads flag then data. The result below is the pair of values in that order.

| Writer | Reader | AArch64 and RISC-V permitted pairs |
|---|---|---|
| Plain | Plain | 00, 01, 10, 11 |
| Plain | Ordered | 00, 01, 10, 11 |
| Ordered | Plain | 00, 01, 10, 11 |
| Ordered | Ordered | 00, 01, 11 |

AArch64 orders the flag operations with STLR and LDAR. RISC-V uses fence rw,w before publishing the flag and fence r,rw after reading it. In this test either one-sided mapping still allows 10. A backend that must exclude that outcome needs both sides or a separately verified equivalent. The model answers do not establish hardware timing, native RV64 execution, all histories, or the correctness of a Rattle lowering.

The AnTT runs use the native nat extension. The two kernels share infrastructure. Mathematical value claims leave source translation, MIR generation, executable behavior, memory safety and end-to-end compiler refinement as separate obligations.
