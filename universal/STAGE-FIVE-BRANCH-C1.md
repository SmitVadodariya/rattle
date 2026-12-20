# Rattle C1: bounded equality branch and explicit trap rejection

The accepted Stage 5 compiler generated these actual typed fixture shapes in the [x86-64 producer](https://github.com/SmitVadodariya/rattle/actions/runs/50605753025/job/156150569042):

- `choose`: typed u32 primitive equality assigned to a Bool; one `Cond`; return 2,779,096,485 on true; empty else; copy and return 2,147,483,649 on fallthrough.
- `trap_probe`: an equality conditional returns normally for equal arguments; non-equality reaches a `Call` and then `Unreachable`. The isolated native Linux x86-64 binary actually reports exit status 132 (SIGILL) with zero stdout when this abort path is deliberately selected. It returns 3 normally on the happy path. This is a rejection control, **not** target abort lowering.

The typed evidence reader exposes the compiler MIR structure. The bounded lowering accepts only the exact single-Cond primitive profile, and all [three consumer jobs](https://github.com/SmitVadodariya/rattle/actions/runs/50605898484) compare to both the real native x86-64 reference and an independent Python oracle. All 4,265 outputs matched byte for byte, with 2,061 true and 2,204 false results. Swapping the actual terminal results changes execution as expected. The full native abort data is rejected even after setting its witness symbol to the allowed `choose` name; no target module is emitted.

| Verification | Execution mode | Artifact and SHA-256 |
|---|---|---|
| [C1 producer](https://github.com/SmitVadodariya/rattle/actions/runs/50605753025/job/156150569042) | Native Linux x86-64 | [17357293358](https://github.com/SmitVadodariya/rattle/actions/runs/50605753025/artifacts/17357293358) `aa31ae9a0d1b20fab155ba31a331a3befe4c32caa04ef17d6900508f050ea16a` |
| [WASM](https://github.com/SmitVadodariya/rattle/actions/runs/50605898484/job/156151018123) | WASM in Node on Linux x86-64 | [17357488913](https://github.com/SmitVadodariya/rattle/actions/runs/50605898484/artifacts/17357488913) `37930ef807ec40837c123942b5052f1e14a33358863452765d82067b9aee7dbe` |
| [ARM64](https://github.com/SmitVadodariya/rattle/actions/runs/50605898484/job/156151017866) | Native Linux AArch64 | [17357737107](https://github.com/SmitVadodariya/rattle/actions/runs/50605898484/artifacts/17357737107) `013b554193b03393d4ef4947aace1ba07ce78263282e827cd64e4ce646108dfd` |
| [RV64](https://github.com/SmitVadodariya/rattle/actions/runs/50605898484/job/156151018138) | QEMU 8.2.2 Linux user mode on x86-64 | [17357941657](https://github.com/SmitVadodariya/rattle/actions/runs/50605898484/artifacts/17357941657) `3bdb933602eb24dd603283c0d63293dbbbc4b370e112a14b4f1b3f21894ced73` |

Actual output SHA `cc0107975ceab3625c097bde220020b53a1b1506d7cacfdec28613b78f952ef4` across native x64, Python, WASM, native ARM64, and emulated RV64. Independent archive verification compared all output bytes and received real MIR evidence; it checked the target machine IDs and exact mutation/rejection receipts.

The first producer's expected direct Abort shape was not observed and was not claimed. The corrected producer records the call plus unreachable actually emitted and only then verifies runtime SIGILL separately. No arbitrary control flow, calls, memory, target trap mapping, native RV64 hardware, full compiler integration or proof is established by C1.
