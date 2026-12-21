# Native ARM64 Core-only Rattle frontend: recovered typed MIR parity

**Accepted evidence:** Real Rattle Core naming and typed MIR generation finished with utility status **0** on both native hosts. A separate readback of the two unchanged native receipts verified **17 byte-identical portable files**, including named-Core digest, raw parse trees, typed MIR, source inputs, independent expectations, and negative controls. This was an evidence-only recovery: no compiler or program was rerun or synthesized to replace those operands.

| Exact case | Result on both hosts |
| --- | --- |
| Branch and function call | Actual typed MIR: entry 18061 calls 18060, which has a real `M.cond`; 2,755 bytes |
| Imported helper and function call | Actual typed MIR: entry 18065 calls the resolved helper 18064; 1,507 bytes |
| Unresolved name | Syntax parsed; no MIR functions; preserved `invalid "nothing visible has this name"`; 286 bytes |
| Wrong return type | Syntax parsed; no MIR functions; preserved `invalid "mismatched types"`; 272 bytes |

Both hosts parsed **64 batches** and named the actual pinned upstream `core` before processing the four fixtures. The named Core result digest is `5f23106dd7db95b6875ecc8c8032d16133a044c65b4b932fed800bbb135107c1` on both. ARM64's frontend time was **7:46.54**, with peak RSS **4,035,196 KiB**. x86-64's was **6:01.77**, with peak RSS **4,246,248 KiB**.

## Original runs, failures and replay

- Tested source: [95788567530afdeef117886032b2f6d140090684](https://github.com/SmitVadodariya/rattle/tree/95788567530afdeef117886032b2f6d140090684/universal/ports/arm64/core-only-mir).
- Original jobs: [native AArch64](https://github.com/SmitVadodariya/rattle/actions/runs/50855334144/job/156962692112) and [native x86-64](https://github.com/SmitVadodariya/rattle/actions/runs/50855334144/job/156962691535). They each reported an outer exit **1** from the artifact postprocessor, because it expected bracket notation and AnTT prints a singleton as a cons expression here. Their frontend subcommand had already completed successfully before that assertion. The original (failed) statuses are preserved and the original comparison job remained skipped. The [first launcher attempt](../arm64-core-mir-launcher-v1/README.md) failed earlier and produced no frontend data.
- Exact original raw ZIPs are here: ARM64 101,326 bytes, SHA-256 `4bd265cc332d62988d99b6e7e9ed25b93084786865ff54b73a87973efd1887a9`, artifact 17463455595; x86-64 101,337 bytes, SHA-256 `7293e3d6a36db7e140ddb9a95834559fddb307ceda22b9460fae8519903db98e`, artifact 17462034133. They preserve the exact original app files, expected outcomes, input hashes and compiler command, native host/ELF, stdout, stderr, exit statuses, parse and MIR. Neither was repackaged.
- The separate named-Core work checkpoints are artifact 17461963110 / SHA-256 `98c8c4ecf891fbda8ea81c648a572b295fe7e71e1dec2e6e10dab04a984a793e` for ARM64 and artifact 17462527659 / SHA-256 `f2d26fd803a1241928984b6f3919836df8e3709bbd3554e2f13517313ac66cbf` for x86-64. Native AnTT CLI checkpoints are 17462591788 and 17461917786 respectively. These larger supplemental handoffs stay in GitHub Actions; the bounded receipts are durable in Git.
- To replicate the evidence-only comparison, decompress the two ZIPs into distinct directories with their top-level paths intact, then run `python3 check.py ARM_DIR X64_DIR`. It checks source revision, architecture, both exit-code boundaries, exact diagnostics and declarations, typed branch/call motifs and all portable bytes. It never executes Rattle or any archived binary.

This verifies a **native ARM64 host** computing the bounded reference frontend under the original target assumptions. It does not verify production frontend correctness for arbitrary source, execution of these programs, ARM64 code-generation, Std bootstrapping, compiler self-hosting or the complete proof. No change to `main`.
