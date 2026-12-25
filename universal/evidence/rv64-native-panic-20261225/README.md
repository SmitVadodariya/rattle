# Native RV64 checked-add panic report and abort parity

## Verified outcome
[Isolated exact candidate c00bc4e3](https://github.com/SmitVadodariya/rattle-rv64-native-check/tree/c00bc4e300f3a6ae597e2f23d105c152268d6ab2), [run 51816866954](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51816866954): both cross and physical jobs passed, including 11 gate regression tests. Native runner reported `Linux riscv64`, `5.10.113-scw1`, `Scaleway EM-RV1-C4M16S128-A`, `thead,th1520`, ISA rv64imafdcsu, MMU sv39; direct execution, not QEMU. The native job verified 145 SHA-256 sealed cross-input files and used byte-identical linked RV64 ELFs.

| Actual original compiler-derived case | Native direct return/signals | Stdout | Stderr |
| --- | --- | --- | --- |
| Original and observation control | 73 | empty | empty |
| Genuine seed-mutated and observation control | 91 | empty | empty |
| Genuine checked-add overflow and observation control | SIGILL (-4) | empty | 79 bytes, exact x86-64 source-location report at 10:5 |
| Genuine relocated overflow and observation control | SIGILL (-4) | empty | 80 bytes, exact x86-64 source-location report at 21:5 |

Both panic reports match the independently compiled native x86-64 executable byte-for-byte, including the typed source path and location. The official interpreter also recorded the actual panic path as UserAbort. The original producer is [run 51815353308](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51815353308), exact source `0d309d021dc84f7fa6957db1235e64cc2e28837c`, artifact 17859622500 (26,931,755 B, SHA-256 e76d32e4d1253ea90f1d2b0bfe6e24fa39c6357c337ac82d31f70355e29a3781). The archived cross ZIP carries the exact selected compiler inputs, typed MIR/packets, x86-64 ELFs and original native/interpreter outputs materialized from that pinned artifact. It is not the entire 26.9 MB original producer archive; the producer ID and digest are preserved separately.

## Recovered failures and material findings
1. [50795818480](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/50795818480), partial typed-body readback. The original export traversed too few statement containers; the panic path was incomplete. Corrected traversal retained the strict packet admission count and authenticated the actual source behind the repository's panicking.rt symlink, rather than assuming the raw link body was Rattle source.
2. [51815605355](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51815605355), authentic producer/access succeeded, but the first no-CRT RV64 test produced SIGSEGV. The native disassembly exposed linker-relaxed gp-relative accesses in the stream lifecycle. Corrected standard entry initialization with local `.option norelax` for `__global_pointer$`. All 8 linked entry/disassembly guards then passed.
3. [51816029377](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51816029377), exact build 4383b616 held the correct SIGILL but QEMU omitted stderr. Original artifact 17860512103 (278,518 B, SHA-256 ed0ae6b568d7f58ae83f7d2793057efc08253f6eccff43326317a1223d9ef3ae). The sealed separate [diagnostic 51816434222](https://github.com/SmitVadodariya/rattle-rv64-native-check/actions/runs/51816434222) traced all four panic ELFs and proved `Unknown syscall 287` (pwritev2) followed by real SIGILL. The final cross run independently reran and preserved the exact trace for its own same ELFs. Recognizing QEMU's omitted syscall as an explicit capability gap does not pass its missing stderr report: QEMU normal cases are exact and panic cases validate signal only. The physical gate still requires the original x86-64 stderr on every panic path; no fallback or fake report is inserted. Eleven mutated gate controls reject incorrect signal, output, report or syscall trace.

## Raw evidence
- physical-exact.zip: original artifact 17860852623, 22 members.
- cross-exact.zip: original artifact 17860626444, 146 members; 145 manifest records + the manifest itself, including actual typed MIR, source, generated C and linked machine-code ELF/disassembly, x86-64/official interpreter receipts, QEMU streams and traces.
- qemu-diagnostic.zip: original artifact 17860382000, 15 members; earlier exact failed ELFs and syscall traces.
- failed-packed-inventory.zip: original artifact 17435097527, 48 members.
- failed-uninitialized-gp.zip: original artifact 17859889413, 117 members.

All 348 ZIP members were CRC/path-checked without executing stored binaries. [check.py](check.py) independently validates the three final/diagnostic raw archive digests, all 145 cross members, physical and cross identity, actual raw outputs, all 8 ELF digests/architecture, and exact native vs x64 report bytes. [readback.json](readback.json) is its actual local result. `sha256sum -c SHA256SUMS` authenticates the complete set. The [source](source/) directory carries a read-only copy of all direct steps from the tested isolated revision, including producer scripts, test gate, C/assembly support and workflows. Source Git blob IDs are recorded in SOURCE-BLOBS.tsv; publication here cannot trigger the isolated workflows.

**Boundary:** This is a genuine physical RV64 result for the precisely bounded, compiler-derived checked-add/abort and ordinary buffered stdout path. It does not establish a general RISC-V compiler, all panic variants, whole Rattle Std, native compiler self-hosting, or the full compiler theorem. QEMU report output remained unsupported, exactly identified and separately recorded. No upstream code submission, paid runner or change to the selected working main was made.
