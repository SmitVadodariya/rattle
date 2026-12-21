# K18 — The original u32 Display/Printer path and exact original literals

[Compiler literal extraction](https://github.com/SmitVadodariya/rattle/actions/runs/50738375740/job/156567675366) · [dual-host Wasm execution](https://github.com/SmitVadodariya/rattle/actions/runs/50738702115) · [x64 receipt](receipt-x64.json) · [arm64 receipt](receipt-arm64.json).

The inspector recovered actual **immutable byte values** from the compiler-owned `Static.initial` declarations, using the original symbol IDs. The unchanged 040 prefix is empty (9515739817512359595), its line suffix is one byte `0a` (9516865717419458434), and the stock decimal/Formatter prefixes are empty. These are byte-checked against the exact MIR static pool, not inferred from stdout. [Literal table](literal-pool.json) · [original original 040 call sites](original040.txt).

Seven new authenticated MIR bodies complete the bounded positive u32 decimal print path: original `Arguments::begin`, `Printer::display`, concrete `fmt_to::<Printer>`, the decimal branch of `integer::show`, radix classification, UTF-8 slice constructor and `Printer::print`. The call uses the compiler's original u32 Display witness and verifies method 1; K16–K17 handle plain formatting, real batch and buffered stdout, and K15 supplies the actual lowered decimal digits. The private `Option::None` room and wasm value-frame adapters are bounded; this is not general Display/Option runtime, shared-memory/TLS, or native compiler ABI.

All **65,585 native 040 expected lines / 704,099 bytes** match on x64 and hosted ARM64 V8 using real WASI, with **no host-supplied digits, literal, formatting or buffering**. These jobs still provide the numeric input sequence externally. Both receipts were independently downloaded and module, generated code and output all matched byte-for-byte. Invalid lifecycle and `/dev/full` trapped; four dirty compiler bodies and one changed literal were rejected.

[Exact tested Wasm](display.wasm.base64): SHA-256 `ff9868daa916cb6c9bea3cbcf3b4ec3dbd5c5ee5c1700d69233966314b0e766c` after Base64 decoding. [Generated code](generated-display.c).

**Exact remaining 040 gate:** bind the original main's two array iterators and two Drop paths, its generated wrapping LCG loop, and its three original compiler-emitted startup/output/exit call points to these verified bodies. The outer test driver still owns that numeric iteration, so this is not yet standalone unchanged 040. No main/upstream change, no paid runners, no high-memory proof rerun.
