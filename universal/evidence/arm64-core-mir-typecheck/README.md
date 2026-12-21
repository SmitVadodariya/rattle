# Native ARM64 check of the exact Core-only reference MIR

**Accepted:** The existing independent upstream `RattleTypeCheck.Items.function_ok` checker ran natively under AnTT on ARM64 and x86-64 with the exact original emitted MIR from the [Core-only frontend checkpoint](../arm64-core-mir-recovery/README.md). The checked body records were embedded without modification and were not recompiled. Independently specified closed headers were used.

Both native hosts returned exactly `"true,true,false,false"` plus a newline with exit **0**. This means the two correct sets of headers were accepted (four emitted functions total) and the two controls independently assigning the selected helper a wrong Boolean return type were rejected. These controls change signatures supplied to the separate checker; they do not change the recorded MIR. The original source and MIR SHA-256, the generated checking module, oracle, actual command, hardware identity, separate stdout/stderr and both exit statuses are in the untouched receipts.

- Source commit: [d601029da10575809a8ec7c5f47ca3e68fe09643](https://github.com/SmitVadodariya/rattle/tree/d601029da10575809a8ec7c5f47ca3e68fe09643/universal/ports/arm64/core-mir-typecheck).
- Workflows: [native ARM64](https://github.com/SmitVadodariya/rattle/actions/runs/50859653895/job/156977793777), [native x86-64](https://github.com/SmitVadodariya/rattle/actions/runs/50859653895/job/156977793375), [verified byte parity](https://github.com/SmitVadodariya/rattle/actions/runs/50859653895/job/156978131614). All three jobs passed. ARM64 check took **0.97 s**, peak RSS **168,664 KiB**. x86-64 took **1.37 s**, peak RSS **167,208 KiB**. These are single check-command observations, not a speed comparison or whole build measurement.
- Original ZIPs: ARM64 artifact 17461644629, 6068 bytes, SHA-256 `2984cfb7e92be2e778d4722ba010180868685a1cbd9561ef0deaf11cbd75da18`; x86-64 artifact 17463197804, 6090 bytes, SHA-256 `7ef958067af0ab5615472b973b3fd9381b18c4a7d1c5e966cfff6e27be7dc0d6`. Independent readback confirmed the eight portable files match byte for byte. Recheck locally with `python3 check.py typecheck-aarch64.zip typecheck-x86_64.zip`.
- Previous original MIR input SHA-256: branch `c920cc2d27e2b2d75ec8ea078cd1e4f17a82cf105cb930b8a2d187afb8191519`; imported helper `518deef3b6090e01684afde298f33bc9bd7723634771346718de5476719c003f`.

This checks scoped MIR typing using the original **x86_64 target assumptions on both native hosts**. It does not execute the Rattle programs, establish absence of runtime faults, prove the compiler, or port the ARM64 code generator, Rattle Std or compiler self-hosting. No paid runner or changes to `main`.

## Next distinct boundary

Execute the exact already-checked functions using an existing Rattle semantic evaluator with the expected observed exit-byte or results **7** and **19**, and retain complete runtime inputs, outputs, diagnostics and exit details separately from this typecheck. If the available evaluator only targets x86_64, clearly label that evidence and don't count it as ARM64 target execution. A general ARM64 lowering/backend is separate.
