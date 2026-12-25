# Early existing case-lowering experiment — native exact evidence

Original candidate [b47c74ba](https://github.com/SmitVadodariya/rattle/commit/b47c74bab36702b06f00d9bf610f74ea9cca6a1e), [native full run51832635107](https://github.com/SmitVadodariya/rattle/actions/runs/51832635107). The clean-checkout diagnostic-only [dd2067bc / run51832944848](https://github.com/SmitVadodariya/rattle/actions/runs/51832944848) differs only in added workflow, with exact same source and unchanged fixture. Earlier profile-only job refusal after capture.py was correct: the disposable observation overlay had already modified Judge sources. This is an orchestration failure, not a kernel regression. Both clean profile-only jobs pass diagnostic accounting.

Linux 24 units,4 cheap,32/32 original corpus. Windows22 unit,3 cheap,8 separately executed native guard/resource witnesses all pass. Original full strict Windows corpus **31/32**, long-list returns actual Memory (exit101). Both full jobs red; Linux only rejected-follow-on observer, Windows full corpus also failed. No production promotion. Seven exact original ZIPs below, 890 total members, 872 internal SHA entries across full/profile ZIPs, all independent hosted digests/CRCs and 8 guard outcomes checked. The two rejected observer ZIPs have three receipt files each and no successful profile manifest.

|Archive|Bytes|SHA-256|ZIP members|Manifest entries|
|---|---:|---|---:|---:|
|rattle-early-case-linux-full-51832635107.zip|75731|07dea1306e1ba1c41863f636d9ea7f90b90c65121680f5062585f8dc42d0637d|336|335|
|rattle-early-case-windows-full-51832635107.zip|42275|9c104a0b8364cc965659b4f85a9db96c308564c32b92372c5539d379016f6b43|148|147|
|rattle-early-case-windows-guards-51832635107.zip|6538|9e943d49b0299481850658dc601f3ab2ad62e2107c7f5c3589ea5fbd45bc1eb7|8|0|
|rattle-early-case-linux-rejected-overlay-51832635107.zip|9911|8e1bc8744f7dc903a06533c943c15abac2416fd431853344be2b9756ecf34724|3|0|
|rattle-early-case-windows-rejected-overlay-51832635107.zip|9917|5e0b1228e75ff073e2e1c8d6c76cc79dd3adca9c508bb3a5f7d566123260a792|3|0|
|rattle-early-case-linux-clean-profile-51832944848.zip|68880|5d040777fbe060319336b007e97b803c08d5f60bf876bbf9e5f8e44133c7a8dc|290|289|
|rattle-early-case-windows-clean-profile-51832944848.zip|34503|b5a1048fa277a8363d5fd5e290cc225cafe918d66a5de1cb04671fe0bf6e7997|102|101|

## Measured progress, not full completion

Linux first 300k variant 20,531,245 -> 15,053,202 heap words, saving 5,478,043 (~26.68%,43,824,344 bytes); wire steps2,523,191 -> 1,913,467 (~24.16% fewer). The 6 changed output frames encode altered resource counts; exact unchanged yes/no assertions remained true, 87 other frames and all96 fixture/input bytes exact. Other 100k cases practically unchanged. Current successful Linux first case stack 5,408,185 evaluation words above context, still above original Windows room.
Profile shows Elim11,587,410 -> 7,935,414 and Con5,343,708 -> 3,517,710, confirming reductions attributed to existing case lowering. Op2,099,993 unchanged; Memo1,499,975 -> 1,499,985.

Windows reaches 8,388,029/8,388,608, still Memory. Compared to the prior exact cap refusal at8,388,294 with no dominant memo hits and8,236 stack words, it reached later processing: Elim5,144,190, Con2,855,862, Op387,877 (55,411 operations), 55,408 Elim table/Con first hits and 1,005,592 evaluation stack words. This is observed stage progress, not full-case pass or equivalent completion.

## Next design gate

Prior census identified lazy redex/constructor pairs as dominant, and earlier case lowering materially reduces both. The next strong bounded hypothesis is to canonicalize **already evaluated symbol-free closed elimination scrutinees** to their known constructor without forcing any computation: the existing run::key uses the same at_hand / built guard for memo arguments. Require exact no-context flag, constructor/numeral head and unchanged evaluator admission; if not already known leave original value untouched. Retain before/after allocation/callsite census and targeted cache-equivalence / unresolved-open negative controls; no user test changes, both full native corpora and eight resource witnesses mandatory. This does not guarantee savings or solve the separate continuation-stack ceiling; reject if no meaningful result.

For residual work, distinguish true live values from allocations with an explicit root/lifetime inventory. Machine::parts/raw/zeros expose Run<'h> cell views which cannot be reclaimed while any borrower may survive; machine::commit/first_over uses offsets and born/youngest ordering; run.rs stack records and packed lowered constants, cached keys (kept/far/hot/near), checker/conv/held/subst/wide/pending/Run references need typed roots. Literal payloads (Big/Str vs Slice) have different reference layouts. Free reuse invalidates offset-age assumptions, so never patch with unchecked bump rollback or naive scan. A demand-preserving typed producer/consumer fusion or explicit scoped arena redesign must provide original wrong-claim/alias/held-symbol controls, exact no cap inflation and independent physical tests. Full compiler theorem is separate.
