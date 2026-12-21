# K35 · Standalone WASI command for the pinned Rattle lending fixture

K34 exposed `lent` to a JavaScript loop. K35 links that exact validated binary into two standalone Wasi Preview 1 commands. The control flow, exhaustive input sweep and exit decisions run inside WebAssembly. The host supplies the real WASI `proc_exit` implementation, not the test oracle, a formatter, the loop, or a mock callee.

| Frozen compiler-produced wrapper | Native x86-64 exit | Official interpreter | Standalone WASI exit | Wasm bytes |
| --- | ---: | --- | ---: | ---: |
| Exact: None and each Some(0…255) must yield Some(1) | 27 | returned 27 | 27 | 326 |
| Negative: None still expects Some(1), first present value expects Some(2) | 2 | returned 2 | 2 | 326 |

The two independently linked commands differ by exactly one byte, the comparison constant. Each wrote zero stdout/stderr bytes. The source input check refused a nonidentical K34 module. A Wasm engine checked both binaries. Native and interpreter outputs in the archive come from the original K34 [run 50850979495](https://github.com/SmitVadodariya/rattle/actions/runs/50850979495), not a new native build. The first run used Linux x86-64, Node v24.24.0. [Actions run 50859171056](https://github.com/SmitVadodariya/rattle/actions/runs/50859171056) repeated the command on hosted Linux x86-64 and ARM64, using Node 22 (Node V8 on both, not an independent engine). Both 326-byte Wasm outputs were byte-identical across the hosts and matched the local run. The 23-entry, unaltered [x86-64 Actions ZIP](evidence/github-x86_64.zip.b64) and [ARM64 Actions ZIP](evidence/github-aarch64.zip.b64) are saved here with [digests and read-back receipts](evidence/hosted.json). Neither demonstrates native ARM64 Rattle code generation or bare-metal attestation.

## Reproduce and inspect

```sh
python3 universal/research/k35/verify.py /tmp/rattle-k35-new-proof
```

Use Python 3 and Node with built-in WASI Preview 1 support. The fresh output directory must not already exist. Each original K34 archive, wrapper source, and compiler-emitted MIR have independent SHA-256 pins. The host checks exact import/export shape and both scratch bytes on return. No packages, network or Rattle rebuild are needed.

`evidence/local-wasi.zip.b64` retains the full local archive (5784 bytes, 23 entries, SHA-256 `ac33a08c86f3cb5db4390c93b97dec51e44bc4567bd227c95f34ee7ae2713ef6`). Its inputs are the original K34 module and exact/negative source and MIR. Its outputs include both Wasm binaries, their digests, raw stdout/stderr, exact native/interpreter statuses, the refused-module diagnostic and machine/runtime metadata. Decode before unpacking. The raw original native/interpreter and K34-target ZIPs remain in the pinned upstream fork [K34 evidence bundle](../archive/k34/README.md).

## Scope and why it matters

The linker appends a narrowly hand-translated wrapper and entry to the pinned K34 binary. Original K34 function bodies are preserved except for five independently checked call index adjustments needed to add one import. This is not automatic MIR lowering. The K34 inputs, borrower and mutation are real compiler-derived; the wrapper translation is only this fixture. The WASI ABI exports one single unshared memory to the host runtime, so it is not an isolation boundary from the host; there is no exported address/borrow API. The only host call occurs after the internal driver returns, and the two-byte cell is cleared before it. The command executes without host re-entry or callbacks into Rattle. This does not establish general references, exported borrows, arbitrary target ABI layouts, full runtime parity, or compiler correctness. Stay on the experimental branch until these separate features are proven.
