# Strict original-cap heap census — native Linux and Windows

Source bc96bb2cc3404bc25e5992fc465cb95f22ecdc4d, [run 51831994901](https://github.com/SmitVadodariya/rattle/actions/runs/51831994901). Both jobs succeeded as **diagnostic collectors**; the original Windows long-list failure is still present. Native Linux baseline and instrumented fixture both passed, Windows baseline/instrumented fixture both exit 101 with actual Memory refusal. Original fixture assertions SHA-256 70c1e1af0a2a3e089c54ad214e3f9d6cf2c46bcdd05117dd8c87325fe6cf8462.

|Artifact|SHA-256|Bytes|ZIP members|SHA members|Frames|Reconciled records|
|---|---|---:|---:|---:|---:|---:|
|Linux 17866393935|7f723e7bf5a7385b4c2ed58a9f973bd805937aa0b6f7ba2c0b8439f455750b62|68888|290|289|93|6|
|Windows 17866072768|6448aa4d87098318cb6ebe1e5868283c395840d3c9e04e32d2a401ffbddfa298|34471|102|101|31|4|

Both exact ZIP bytes match hosted SHA-256 and every internal manifest member, CRCs intact. Original raw input/output/actual overlay patch/host receipts preserved in each ZIP. The separate JSON files are exactly extracted members.

First 300k list variant Linux successful heap: 20,531,245 words; Elim 11,587,410, Con 5,343,708, Op 2,099,993, Memo 1,499,975, raw scratch only 42; equivalent evaluation stack high 9,602,477 vs context 4,194,304. Windows first refusal at 8,388,294/8,388,608 heap: Elim 5,292,084, Con 3,096,033, Op 21, raw scratch42, no first/table hits for those dominant kinds. Earlier physical backing witness has 157,155,328 managed bytes available. This proves the present bottleneck is allocation of lazy eliminations/constructors before reaching final arithmetic, not raw scratch or heap room padding. A possible early existing case-lowering experiment must be judged on actual unchanged results; even reducing heap may expose a stack/continuation bottleneck. These are allocation counts, not a complete root/liveness proof. No production merge or formal proof claim.
