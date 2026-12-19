# Independent verification 024–026

## Array sums under Linux user emulation

**19 December 2026 replay.** The [072 checker](../standalone/check_targets.py) rebuilt 024 inputs, signed sums, alignment padding and untouched bytes independently for both targets. All 18 [saved runs](../evidence/072-targets.txt) matched. The [latest local audit](../evidence/077-audit.txt) lacked QEMU and the cross-assemblers, so this adds no fresh emulation result.

[Run 50456005357](https://github.com/SmitVadodariya/rattle/actions/runs/50456005357/job/155684611848) replayed the words in reports 016 and 017. Both aarch64 and riscv64 matched 1,028 array sums and the complete 544,832-byte data segment per architecture. Python independently builds signed little-endian input arrays, aligns each result to eight bytes and checks input, padding, result and trailing guard bytes. One ELF per target executes all cases. The wrapper supplies registers and returns after the fixture. This tests hand-written instructions under QEMU, without validating a Rattle compiler, the whole ISA, physical hardware or concurrent behaviour.

## Floating-point arithmetic

Run python3 universal/research/025-rounding.py with Node available. For each width, 26 boundary values give 676 ordered pairs plus 2,048 seeded finite pairs. Each pair exercises add, subtract, multiply and divide. Operands and results pass through integer reinterpretation in WASM. Python uses exact fractions and rounds once to nearest with ties to even. The comparison includes signed zero, overflow to infinity and gradual underflow. NaN output is compared by class. Inputs exclude infinity and NaN. This test does not check NaN payload selection, fused arithmetic, or Rattle strict-mode fault exclusion.

Three local changes to the reference were detected independently. Rounding ties up failed on the smallest positive binary32 subnormal divided by two. Flushing subnormal results failed on zero plus the smallest positive subnormal. Dropping zero signs failed on negative zero minus positive zero. The changes were discarded.

## Compiler dependency

Stage one at c749221 uses one worker. The upstream steps script passes JOBS through to compile_with_antt and documents a per-job estimate up to 4 GiB. This does not bound total runner memory or establish that the trial will finish. Require a successful stage-one executable and digest, followed by later bootstrap stages and the independent recheck before making claims about the compiler.

[Combined workflow d77e3f1](https://github.com/SmitVadodariya/rattle/actions/runs/50456067459/job/155684790540) passed the Node fixtures, 12 ABI runs, both array batches, and 10,896 floating-point comparisons per width.
