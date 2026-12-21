# Rattle P1: native ARM64 private-record, counted loop and switch

The original 27-statement compiler-generated P1 MIR now lowers to an actual AArch64 target ELF. The original source and binary/typed MIR were not changed. The native Linux ARM64 runner executes the ELF directly. Its disassembly has a strict increment and real backedge, two switch cases and a default, three scoped stores and four loads, with no calls from the generated function or materialized dead static address. A separate native C ABI measurement confirmed the private Pair is eight bytes with four-byte alignment and field offsets **0 and 4**. The C harness only supplies inputs and records return values.

| ELF | Native observations | Change from original |
| --- | ---: | ---: |
| Exact original typed MIR | **4,265** results; byte-identical to the Stage 5 x86-64 executable and upstream interpreter output and the independent algebraic oracle | — |
| Four-trip bound sensitivity | **4,265** exact oracle matches | 4,265 results changed |
| Post-loop write moved to the right field | **4,265** exact oracle matches | 4,252 results changed |

The two controls change exactly one typed field each and are not new compiler-derived programs. All three target executions exited **0**, with empty stderr. Each measured **1,384 KiB** peak RSS for its target process only, not compilation, bootstrap or proof. **Nine** invalid forms refused before assembly, covering broken loop/exit, duplicate or unreachable case, live static address, invalid store field and wrong geometry.

- [Native CI 50868304248/job 157008170132](https://github.com/SmitVadodariya/rattle/actions/runs/50868304248/job/157008170132) on `ubuntu-24.04-arm`, tested revision [6bedce12a1f3f73953c8b571932dfcbb537bae38](https://github.com/SmitVadodariya/rattle/tree/6bedce12a1f3f73953c8b571932dfcbb537bae38/universal/ports/arm64/p1-record-loop-native).
- [Original compiler-produced source/MIR and native/interpreter ZIP](../../ports/arm64/p1-record-loop-native/p1-stage5-original.zip) is unchanged, 71,553 bytes, SHA-256 `ecba5ca4e7c8b610bd5bed8828f72ee52ec5d2adc766a7480eff6dcdfd72e6a8`; its provenance is [Stage 5 P1 job 156163095618](https://github.com/SmitVadodariya/rattle/actions/runs/50609719283/job/156163095618).
- [Original native ARM64 Actions ZIP](native-aarch64-p1-private-record-loop.zip), [artifact 17465419882](https://github.com/SmitVadodariya/rattle/actions/runs/50868304248/artifacts/17465419882), **302,735 bytes**, SHA-256 `c5ee70be675ee866f3d9da64e0e950555701b5d400fd3882ac47f0eeaab8c090`. The complete per-file manifest checks. Inputs, expected and actual bytes, actual ELF/assembly/disassembly, command stdout/stderr/exits/time, ABI, and all refusals remain in the untouched ZIP.
- [Independent readback](readback.json) verifies all 187 archive members and uses a separate source-level replay for the original and both controls. Run `python3 check.py native-aarch64-p1-private-record-loop.zip` to recheck without executing stored binaries.

This proves execution only for the closed private record and bounded switch/loop slice. It is native on a hosted ARM64 VM, not bare-metal attestation, and makes no claim of general record/loop lowering, Rattle Std/self-hosting, or the full compiler proof. `main` was not changed.
