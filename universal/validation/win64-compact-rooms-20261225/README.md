# Strict memory experiment: actual Windows/Linux evidence, 2026-12-25

Tested source: [135b3b21a2999787155db6044639073b5a54d6e8](https://github.com/SmitVadodariya/rattle/tree/135b3b21a2999787155db6044639073b5a54d6e8). GitHub Actions [51815489072](https://github.com/SmitVadodariya/rattle/actions/runs/51815489072). The candidate is experimental; do not treat the strict-memory branch as fully green or replace the combined 768 MiB Windows baseline with it.

The corrected compact allocation removes unused padding from three memo tables while preserving stack, heap, code windows and the exact 256 MiB / 8,388,608-word limits. Prior four-room experiment 73ff32a was rejected after its tests exposed the stack/window invariant. Windows native guard tests (8 exact tests) pass; 22 normal unit tests and 3 focused hypothesis cases pass. The unchanged full corpus succeeds on Linux (32/32, none ignored) and fails on Windows (31/32, none ignored). The only failed exact case is `the_length_of_each_tail_of_a_long_list_is_found_once`; the original assertions have SHA-256 `70c1e1af0a2a3e089c54ad214e3f9d6cf2c46bcdd05117dd8c87325fe6cf8462`, identical on both hosts. No assertion or limit changed.

Native Windows max-size allocation reports 106,954,752 charged bytes, with 1,572,864 bytes compact padding saved and separately 7,864,320 previously saved by bounded near-table storage. Actual 200 simultaneous public session admissions were 17 accepted, 183 explicitly refused, and subsequent surviving/recovery frames remained valid. This is a bounded native result, not a general throughput guarantee.

## Residual reason
Windows instrumented runs reached heap 8,388,294/8,388,608, with only 314 words left and a Memory response at the exact configured logical task maximum. Managed backing still reported 157,155,328 bytes available at that event. The comparison Linux observed 20,531,245 and 20,531,293 logical heap words for one long-list variant (its configured task room is significantly larger). These measurements distinguish logical working-set pressure from allocation/accounting failure. More machine backing/padding removal alone does not establish that the long-list fits the stricter logical cap. Any follow-on must reduce actual live logical demand or prove a semantics-preserving reclaim/reuse strategy; do not silently increase the configured cap or alter the long-list assertion.

## Preserved exact evidence
All three ZIPs below were downloaded from GitHub Actions, checked for CRC/path safety, and verified against their size/SHA-256. This directory stores original zip bytes, not rewritten output.
- Linux full frames: artifact 17860251688; 336 ZIP members; 108 complete instrumented input/output frames across two case types and three long-list variants; original full test corpus log.
- Windows residual frames: artifact 17860083729; 148 ZIP members; 46 complete instrumented input/output frames; full original corpus log and observation-only patch, native long-list refusal.
- Windows native guard: artifact 17859334367; 8 exact test logs including the native allocation and ordinary public capacity receipts.

Run `sha256sum -c SHA256SUMS` in this directory and inspect `summary.json` inside each frames ZIP. The instrumented code adds observation only and does not constitute the unmodified runtime itself. No full compiler proof, physical RV64 or non-Windows port claim is made by these receipts.
