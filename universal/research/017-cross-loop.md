# Report 017 · Cross-architecture array sum

**19 December 2026 review.** The [014 interpreter](014-rv64i.cjs) now rejects fractional and out-of-range instruction words, invalid program counters and invalid step limits before changing state. Earlier JavaScript coercion let three malformed words execute as a valid ADDI. The [071 regression record](../evidence/071-validation.txt) includes 13 new controls and successful 015 and 017 integrations.

Run `node universal/research/017-cross-loop.cjs` from the repository root. For every length from 0 through 256 the harness generates four signed 32-bit patterns. These are a multiplicative sequence, INT32_MIN, INT32_MAX and alternating +1 and −1. An initial four-byte pad for odd lengths aligns the final eight-byte store.

| Target | What runs |
| --- | --- |
| WebAssembly | A binary loop instantiated by Node. The harness also checks all memory after the fixture for the 0xa5 sentinel. |
| RV64 | Seven words in [017](017-cross-loop.cjs) interpreted by the [014 RV64I subset](014-rv64i.cjs), with a budget of 5n + 2 steps. |
| AArch64 | Six fixed words interpreted by [016](016-arm64-loop.cjs), including the zero-length branch and signed post-indexed load. |

All three return the low 64 bits of the BigInt sum and store it after the inputs. The harness checks the return and the entire fixture buffer. The [063 replay](../standalone/README.md#063) confirmed 1,028 inputs and 3,084 target runs. It corrects the earlier description of the ARM loop as a direct semantic reference. The program is unchanged.

[024](024-loop.py) separately embeds the same ARM and RV words in Linux ELF harnesses for QEMU. Neither check establishes hardware execution or correctness of a compiler backend.
