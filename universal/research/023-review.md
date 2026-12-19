# Independent review of Rattle Universal

Baseline inspected at [689620e](https://github.com/SmitVadodariya/rattle/tree/689620e311d1900cee16fbf4d0b87058b10d7793). Research fixtures are separate from compiler implementation.

## Evidence and limits

**Follow-up on 19 December 2026.** The baseline observations below describe the earlier revisions. The [checkpointed Stage 1 run](https://github.com/SmitVadodariya/rattle/actions/runs/50493443067) later completed its frontend with 76 crates and 2,679 MIR files. The [snapshot](../evidence/078-stage-one.md) records the backend status separately. [Windows export and layout](../evidence/048-049-windows-layout.md) and [allocator and relay](../evidence/050-windows-relay.md) results now cover more than the original namespace test.

For 009–011, the 948 detections include intermediate changes. Of 1,000 substitutions, [694 have different final outputs](../evidence/077-witnesses.json), 52 use the same local for AND and OR, and 254 lose every differing bit in the common suffix under the [077 analysis](../standalone/README.md#077--which-mutations-change-final-output). Sharing the generator and interpreter removed dynamic evaluation in 010. Its [median runtime](../evidence/070-timing.json) fell from 3,999 to 781 ms on the review host.

- [Stage zero](https://github.com/SmitVadodariya/rattle/actions/runs/50448296786) succeeded. Its workflow builds AnTT, generates sources and checks selected outputs. It does not check a compiler fixed point.
- [Windows namespace test](https://github.com/SmitVadodariya/rattle/actions/runs/50453664574) passed for a synthetic client. Native Windows support still needs the real source tree, links and allocator.
- [Stage one trial](https://github.com/SmitVadodariya/rattle/actions/runs/50453114171) at c749221c929a12b55211f1097dd771d2f1cf91c4 uses a single worker with a 60-minute bound. Require an executable and its digest before crediting this stage. Stages 2–5 and KERNEL=both require separate evidence.
- [QEMU receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50455556184/job/155683204137) covers six depths per target. Run python3 universal/research/019-emulate.py with GNU cross-binutils, Node and qemu-user. The Linux callers embed report 018 words, pass 2 through 9 after depth n, check a preserved register and SP, and write the result. Expected bytes encode 44 + n(n+1)/2. This tests hand-written functions under emulation. No physical CPU, Rattle output or proof verdict was used.

## Floating-point lowering decision

See [Operators.antt](../../rattle/logic/semantics/language/src/Operators.antt) and [020](020-extrema.cjs). For min, select y when x is NaN or y < x. For max, reverse the ordered comparison. Evaluate operands once and reuse locals. If x is NaN the result is y. Otherwise a NaN y makes the ordered comparison false and x wins. Equal ordered operands also keep x, including opposite signed zeros. The remaining pairs are strictly ordered. This covers every value class under the assumption of IEEE comparisons, with NaN payloads outside this test. Keep minimum/maximum separate. Preserve the existing MIR mode check for a resulting NaN.

Raw WASM min/max diverged on 80 single-NaN and four signed-zero observations among 484. Compare/select matched all. Example: min(+0,-0) must retain +0. This is a lowering design test, not a reported compiler bug.

## Memory and vectors

[Bytes.antt](../../rattle/logic/semantics/language/src/Bytes.antt) requires uniform byte provenance. Even if every byte has its original numeric value, changing one tag can remove block identity. [021](021-provenance.cjs) covers block tags, both byte orders, mixed copies, exposed pointer casts and reused addresses. Function, table and foreign provenance, uninitialized values and a memory simulation proof remain open.

[022](022-simd.cjs) shows why a true byte represented as 1 must expand to 255 before v128.bitselect. It covers every 16-lane boolean mask on selected data, plus 1,024 wrapping i32x4 additions. General vector lowering remains open.

## Proof-checker source review

[Fast kernel](../../antt/kernels/judge/src/lib.rs) requires unwinding and explicitly allows unsafe code in raw. [Second kernel](../../antt/kernels/proved/src/lib.rs) checks overflow panics across four crates at open and uses explicit unsafe store construction and pool joins. Its header records trusted wire decoding, session state, admission and answer encoding. [Cargo](../../antt/Cargo.toml) enables release overflow checks. Confirm the effective flags for each embedding and retain a fresh-cache denial test alongside positive checks. The [kernel proof scope](../../antt/docs/kernel/proved.md) excludes independent reproduction of the unpublished Lean proof from this tree. No kernel soundness claim follows from this review.

[Combined regression run](https://github.com/SmitVadodariya/rattle/actions/runs/50455727149/job/155683730237) at 572c87d passed all 19 Node fixtures and both QEMU targets.
