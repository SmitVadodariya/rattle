# Original x86-64 Core frontend operand

This is the original **101,337-byte** Actions ZIP of [native x86-64 job 156962691535](https://github.com/SmitVadodariya/rattle/actions/runs/50855334144/job/156962691535), artifact 17462034133, SHA-256 `7293e3d6a36db7e140ddb9a95834559fddb307ceda22b9460fae8519903db98e`. It includes reusable exact app input files, expected outputs, the content manifest of the pinned source, the actual original language-tool command, separated frontend stdout and stderr, frontend exit 0 and outer exit 1, source revision and platform, actual AST and MIR files and the named Core digest. The larger original work checkpoint and CLI remain as Actions artifacts 17462527659 and 17461917786.

The real front end completed in **6:01.77** and peaked at **4,246,248 KiB**. It parsed 64 syntax batches and named the pinned real Core and all four test crates. The two positive typed programs emitted four total MIR functions, entry 18061 called 18060 with a real conditional in the first helper, and entry 18065 called 18064 via the imported helper. The two negative bodies parsed and emitted genuine frontend refusals, respectively “nothing visible has this name” and “mismatched types,” with no code definitions. Nobody executed the generated programs; this is a name-resolution/type-lowering result, not a runtime claim. The outer red status came from its Python assertion expecting [p] notation when the AnTT receipt uses cons notation. The test was not rerun or modified to obtain these exact operands.

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| branch MIR | 2,755 | `c920cc2d27e2b2d75ec8ea078cd1e4f17a82cf105cb930b8a2d187afb8191519` |
| imported-helper MIR | 1,507 | `518deef3b6090e01684afde298f33bc9bd7723634771346718de5476719c003f` |
| unresolved-name refusal | 286 | `4621d02943802d3410762f2127ba8d612d9a41cd63024422458a1153c036e13e` |
| type mismatch refusal | 272 | `c24e52e543637e16ee913943c6e21f4d3cc109210d194949140c5ad1bad4c0d7` |

Exact normalized named-Core body SHA-256: `5f23106dd7db95b6875ecc8c8032d16133a044c65b4b932fed800bbb135107c1`. This file is useful for x86-64/ARM64 native differentiation and **does not yet certify** the other operand or cross-host byte equality.
