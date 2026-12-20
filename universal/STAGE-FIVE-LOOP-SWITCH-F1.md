# Stage 5 F1: one compiler-generated bounded loop/switch in WASM

Scope: one unmodified, checked-in Rattle fixture, not generic flow, full 040, or
a port of its I/O runtime. Existing L2, E1 and M1 evidence remains unchanged.

- Rattle native Stage 5 compiler `f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`
  produced the typed MIR in [reference run 50609110670](https://github.com/SmitVadodariya/rattle/actions/runs/50609110670/job/156161172556),
  head `533352bc0f44d6a5a6f83b958a258d9aede99a93`.
- [Actual WASM execution](https://github.com/SmitVadodariya/rattle/actions/runs/50609414435/job/156162125748)
  was green on `55d8adb645493fc4585faf53f550ec0409576ae9`. It accepted only the
  measured typed shape: unsigned counter starts at zero, compares <5, takes
  cases 0/1 or default, increments strictly, and exits the exact enclosing
  block. A completely unused typed static address is erased, not dereferenced.
  The validator decodes the one `loop`, one `br_table` and branch depths;
  WASM has no imports, memory, or calls.
- Real native x86-64, upstream MIR interpreter, WASM, and algebraic Python
  oracle produced identical 4,265 lines / 44,007 bytes
  `a0bc4412d828aff7c9e1c6ba5feaf4b298f58011554663715f85544e054a9330`.
  The interpreter exited 0 with no stderr and only the known reference runner
  formats results. The WASM function returns a scalar, not a formatted string.
- Six negative witness controls (unbounded-style comparison, zero step,
  duplicate switch case, wrong exit depth, live static pointer, unsupported
  load) refuse before creating code. A separate sensitivity-only <4 variant
  changes all 4,265 results; it is not compiler output or acceptance evidence.
- Actual MIR SHA-256 `b70cb1c2a6ef2ab283dd5c3fba0803a80cd6927cc38b5b342912535c9bdff295`;
  typed MIR dump `3078a2400c6c18919cde42e322e96d0c1c630ea7174e43a8fb49e42baaa5000e`;
  WASM module `b23a08aafac8a65c0d907dfd439847ea3484d03111881426016bf0ab9b7c4632`.
- Provider artifacts: references `17359132583` (67,976 B, ZIP SHA-256
  `64cbdf983d9bc63d432dc68be30719f76f5e204d734ce52c2f935e9b06ca1a35`),
  WASM `17358603785` (92,014 B, ZIP SHA-256
  `b0924bdc00b2efd9ae9a282502353560d6cae75b073b689b7d442435c6233a2a`).
  An independent full readback checked both ZIPs and all result/MIR bytes; a
  private owner archive has SHA-256
  `427548a745fc36cf05730403b805c07d72b435d5c100d20a106a28b7d23bbf68`.
  Compiled outputs not committed here.
