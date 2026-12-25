# Native Judge result, December 23, 2026

Source commit [a13e8a05](https://github.com/SmitVadodariya/rattle/commit/a13e8a054989963ebef0bf841fe359d8a908eea4); [MSVC Windows 2025 and Ubuntu native CI](https://github.com/SmitVadodariya/rattle/actions/runs/51234103922).

The unchanged 32-case semantic corpus advanced **30/32 → 31/32 on native Windows**; Linux passed 32/32. Zero ignored on both. Shared-hypothesis application now matched all 15 corresponding original input verdicts. Both native systems independently accepted the original and rejected the one-token counterexample. All six native Windows admission/backing/recovery tests passed again. For 200 opens, the public interface admitted 15 and explicitly refused 185; held and reopened sessions remained usable. The HYP memory-bound case is still red. This is not a full compiler theorem, broad security assertion, or main release.

The remaining 300,000-cell long-list test returns Memory where Linux returns yes and no; subsequent Windows frames do not exist after the assertion. In a separate instrumented Linux reference run, 1,931,121 of 1,931,235 elimination-object allocations on the completed frame originated at the HYP instruction. Enabling a ready-operand shortcut in two measured paths did not fix it; no such shortcut was shipped. Next investigate lifetime and compact representation of pending eliminations, with the same byte/step ceilings and both accepting and rejecting controls.

[Checked pairs](evidence/comparison-a13e8a05.json) and [native counterexample receipts](evidence/positive-counterexample-a13e8a05.json). All 13 original GitHub artifacts from five runs were checksum-verified and sealed in the owner’s evidence archive, sha256 `ca473f05f41cce1b7c242dbcb8066093ec8340881e83b5f73c2823c2de6f688a`, 281374 bytes. The previous baseline originals are also under this directory. No unsupported compiler_satisfies_claim claim.

| Raw final run artifact | SHA-256 |
|---|---|
| win64-public-admission-51234103922-1 | `c732d11199b11b89ead918970771192438b6189ee8cdf33c22f1b22fafe2769d` |
| judge-remaining-windows-2025-51234103922-1 | `a58f357cd6063795f892ecee798ed64605cb944d18c5368048f138639de6d5e2` |
| judge-remaining-ubuntu-24.04-51234103922-1 | `720d4d6b7f87e24ff62245f025f19988f6be99ce784da16a40022a0e741a0984` |
