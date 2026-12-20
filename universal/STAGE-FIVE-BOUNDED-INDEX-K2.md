# Stage 5 K2: actual compiler-emitted bounded projection in WASM

[Source reference run 50614676762](https://github.com/SmitVadodariya/rattle/actions/runs/50614676762/job/156178666388)
used the accepted Stage 5 compiler
`f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0`.
The 18-statement typed witness is a single unchanged Rattle fixture,
`indexfixture::candidate::checked`, not a substitute iterator.

- Actual concrete type terms are `Type(Int(U32)), Const(7), Array(0,1)`.
  The first effectful decision is unsigned `Ge(Usize,index,7)`: rejected indices
  return the disjoint all-ones scalar before any storage initialization or read.
- An admitted index sees one lexical storage root initialized once with all
  seven array elements. Actual MIR computes direct `Element(Copy(13))` on that
  root and then loads one scalar through that address. There are no generic
  or direct calls and no typed pointer escape. Accepted return values always
  have bit 31 clear.
- [Target run 50614976435](https://github.com/SmitVadodariya/rattle/actions/runs/50614976435/job/156179603449)
  checks J1's exact geometry and independently sealed K1 memory32 context.
  It rejects any x64 geometry supplied under the WASM32 name, instead of
  copying x86 field offsets. On the only admitted branch, index is in [0,6];
  address is four times index, aligned to 4, max offset 24 and end <=28.
  This allows an i32 address with no multiply wrap. The independently decoded
  WASM instruction stream has the dominating unsigned guard, seven fixed
  initializing stores, one dynamic load, and no call/import/exported memory.
- All 4,265 native x64 / official MIR interpreter / independent oracle /
  actual WASM results matched exactly (46,132 bytes, 1,563 admitted and
  2,702 explicit non-admissions, including high-bit unsigned inputs).
  Six altered typed shapes and a wrong target context leave no output module.
  A test-only collapse to slot zero changed exactly 1,346 results; neither
  that module nor altered input is acceptance evidence for general indexing.

## Sealed evidence

| Record | SHA-256 |
| --- | --- |
| Actual binary MIR | `f244af059daa2344e817db7104636984d3a194a13eb98b27c647c021147523e4` |
| Typed MIR | `6a354624784cacc642b177dddc65717888a9ceda596f1c8f8c87adbf5340d293` |
| Actual WASM | `d479de260d912573993e7336826319492f86f6b6ac8b5f1846a4f73175b8096c` |
| Exact observations | `d146cb5cf8fcdc9b672ce9dc8385f039436d5fcf82d85581be363afc29df1e52` |
| Native reference 17360874825, 303,065 B | `cc57c49557359b35f471cc3b6d10b21715f45b91ab0b2e87aada41f00b904150` |
| WASM evidence 17361536585, 53,891 B | `328c88882a2c8d8f279e9f8e1999b31642096134cae9a2a5a8b071f359a2734d` |
| K1 layout 17361506633, 46,425 B | `d71a7b719b3de9cd9afca5234ee6c7889179fd192834d88dd82603a6cde2b0e7` |
| Exact private bundle, 405,072 B | `366e0900bf19259b4fb7bccc807470b6ade8645d9133aea9e4f68f740498a65c` |

All three original provider archives were independently read back and their
equal observed results, typed MIR, layout anchors, and seven negative
controls verified. No native default or upstream path changed. This proves
only one closed bounded dynamic projection. The real iterator transition,
partially initialized Slot state, tagged value handoff and cleanup are separate.
