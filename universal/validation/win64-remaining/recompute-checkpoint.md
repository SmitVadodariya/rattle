# Win64 bounded unrolling checkpoint

Review only. Reference run [51232679644](https://github.com/SmitVadodariya/rattle/actions/runs/51232679644) at e895e6a43f445835283ee618d1797b7ecbb47aca: native Linux 32/32; native Windows MSVC 30/32 (zero ignored on both). Six actual Windows guard/resource checks passed. Of 200 ordinary session attempts 15 succeeded, 185 refused; held sessions remained usable and a later open recovered. No main merge.

| Original GitHub artifact | SHA-256 |
|---|---|
| win64-public-admission-51232679644-1 | `eb850ada44a1b08e62d940ee89090adb767b52b69235cf456fd40d29b2f7c51c` |
| judge-remaining-ubuntu-24.04-51232679644-1 | `4d60b4b96d52c6c39c8cded61a62a4857313cbe2a7f5fbc12f7ef3156175b15d` |
| judge-remaining-windows-2025-51232679644-1 | `90a22faf9aeb23c1c7734ac855126d1e7ae820e9dab67d395f6618980db590fb` |

The paired original archives' internal manifests were verified. All 46 common frame inputs matched. Windows returned Memory on three verdicts where Linux returned yes, yes and no respectively. [Frame comparison](evidence/comparison-e895e6a4.json). Windows interrupted the Tails fixture at the existing first assertion; the subsequent 62 Linux reference frames were not observed there.

A separate Linux diagnostic used the same 8,388,608-word ceiling but is not native Windows evidence. On failing shared-hypothesis input, memo-key objects occupied 4,711,378 of 8,388,001 heap words. Tails had 5,292,084 elimination words plus 3,096,033 constructor words. Eight retention/cache-parameter variants failed both original cases. Omitting only the small recursive-unroll memo allocation changed 30/32 to 31/32 under that ceiling. The candidate always runs the same evaluator, preserves flags and input checks, keeps the optional audit path unchanged, and does not change public costs/limits or asserted verdicts. The original shared fixture and one-token false conclusion gave YES and NO respectively. [Bounded local diagnostic log](evidence/small-room-before-native.log). No claim of improved native result until its CI finishes. The long-list working set and the full-compiler theorem remain separate and open.
