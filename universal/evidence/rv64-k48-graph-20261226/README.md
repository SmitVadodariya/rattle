# Physical RV64: genuine acyclic signed/unsigned multi-helper K48 graph

The original Stage-5 compiler/reader source-only artifact at [68fa88c0](https://github.com/SmitVadodariya/rattle/tree/68fa88c0b71e39d93aa980f5efc65d42b77f56e1/universal/research/k48/evidence/native.zip), SHA-256 4be63b7ad68b80e471ed0f98c7841281967f9b98e0b586e77db86eafa30e10c2, is reused byte-exact. No original compiler producer duplicated. Wasm K49 verification of the same source is separately tracked at [c58b4a7d](https://github.com/SmitVadodariya/rattle/tree/c58b4a7d6b4d0b0a84e4570fda9c01850db7f64d/universal/research/k49/evidence). This physical target gate translates all three source functions from their actual typed packets:

```
listall::main -> route::adjust(i8,u16)->i16 -> mixlib::mix(u8,u16)->u16
        |----------------------------------> mixlib::mix(u8,u16)->u16
```

The original K44 leaf is unchanged; the new bridge computes signed magnitude, converts to u8, calls the exact unsigned helper, checks u16→i16 conversion, and chooses signed negative or positive arithmetic. The root contains genuine nested loops, early returns and structured exits. The lowerer now admits an explicit acyclic graph with two distinct helper signatures. It refuses foreign callees, recursive bridge, root call from helper, wrong argument width, unsupported cast/strict operation and incomplete packet. Actual source-only packet authority remains false; independent physical backend admission is limited to these precise fixtures. Every strict arithmetic operation is computed in wide integer domain and checked before conversion. Physical images are freestanding roots with actual linked helpers and narrow signed/unsigned ABI, no leaf harness.

## Genuine source and physical outcomes

| Original source | Original unproved x86 status | Actual original interpreter | New checked physical RV64 |
| --- | ---: | --- | --- |
| exact | 51 | returns 51 | returns 51 |
| wrong_route | 4 | returns 4 | returns 4 |
| wrong_tail | 5 | returns 5 | returns 5 |
| cast_fault | 43 | LossyCast at route::adjust [5] | SIGILL, typed LossyCast, actual 35003 |
| leaf_overflow | 43 | Overflow at mixlib::mix [3,2], route [4], main [1] | SIGILL, typed Overflow, actual 70000 |
| bridge_overflow | 43 | Overflow at route::adjust [7,2] | SIGILL, typed Overflow, actual 33147 |

The fault inputs are outside the original unproved native safety guarantee. Original native fault equivalence FAIL_OR_UNPROVEN remains explicit: x86 returns normally with 43, interpreter faults. New physically executed checked target guards produce correct source-derived category and typed site with actual offending value, not claimed as original x86 parity or identical interpreter-driven OS behavior. Primary valid images match original x86/interpreter status and empty streams; primary invalid diagnostics are separately new checked target behavior.

Independent observer images capture actual nested helper entry and return order, values across signed/unsigned casts and real loop/structured exits. Complete edge counts exact 9219 (4609 bridge, 4610 leaf), wrong_route 2 (one plus one), wrong_tail 9218 (4609 plus 4609). Faults have 1/0/1 completed edges (only leaf may return, bridge never returns). The actual leaf-overflow observer enters root→bridge→leaf and faults before any completed inner edge. All raw observer events are compared byte-for-byte to independent source enumeration. Malformed packet checks: 4 leaf, 11 bridge, 15 each valid root, 7 each fault root. The 12 physical ELF images are six genuine original source roots × primary/observer, not 12 distinct original programs.

The original source graph has one typed bridge→leaf call; optimized machine code splits negative/nonnegative bridge paths into two mutually exclusive calls. Root may similarly clone the loop's first bridge call. The first conservative static check failure is preserved in [FIRST-CROSS-FAILURE.md](FIRST-CROSS-FAILURE.md). Corrected machine-check accepts the reviewed 1/2 bridge leaf geometry while verifying exact typed graph and full executed nested trace; durable readback includes exact per-image observed static counts, distinct from source call counts.

## Archive and reproducibility

Corrected physical candidate [1a75520f](https://github.com/SmitVadodariya/rattle-rv64-native-check/tree/1a75520fb511fa62c9cfe8f7ce49fdc9fac51bff/rv64-k48-graph) and CI [51842088007](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51842088007). `k48-graph-cross.zip` and `k48-graph-physical.zip` are unchanged original job artifacts. Cross nested `original-k48.zip` contains all original 169 source/reader/typed/native/interpreter artifact members. Source, packed MIR, JSONL packets, original outputs, generated code, ELF bytes+headers+disassembly, actual board and raw target observer traces all preserved. `verify.py` independently checks exact containers, original provenance, complete manifests and raw actual output bytes; invoke with the hashes in readback.json, no archived binary execution required. Prior raw failed target cross retained separately. Main untouched.

This is concrete bounded physical acyclic graph and signed/unsigned trap-boundary evidence. It does not prove general call graphs, recursion, borrowing/lifetimes, universal ABI, whole compiler/self-hosting, or a formal proof. Next distinct native work is genuine typed aggregate storage/borrow (e.g. K42/K38 original Option lent private-cell helper) with explicit ownership/layout admission rather than extending scalar case counts.
