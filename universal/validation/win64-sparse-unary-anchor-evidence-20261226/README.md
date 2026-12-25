# Strict sparse exact-anchor native result — **REJECTED**, not promoted

Candidate d16c6553e1c25c55835dd08f3b25d41356c93596, [CI 51843361798](https://github.com/SmitVadodariya/rattle/actions/runs/51843361798): Linux job160279035542 failure; Windows job160279035796 failure. Main pinned 2cc62e4c6173dd9abad70bbe476d6b3f50c0515a; original 256 MiB overall, 8,388,608-word Windows heap, 2,097,152-word stack policy and original step allowance untouched.

## Exact actual outcomes

- Linux ordinary 28/28, cheap 4/4, native, independent plain and always-lowered typed tests 2/2 each. Windows ordinary 26/26 with eight explicitly run separately, cheap 3/3, typed 2/2 and all eight actual native admission/Job/recovery guard tests passed. Both original native corpus 31/32, no ignored corpus cases; Linux additionally regressed from the previous 32/32. Both native original long-list fixture actual output stops at first 31 of 93 complete frames: **Linux Steps**, Windows Memory. Never classify either as pass.
- Exact original assertions SHA256 70c1e1af0a2a3e089c54ad214e3f9d6cf2c46bcdd05117dd8c87325fe6cf8462. For each host, all 46 input frames and 46 open-state frames equal prior unary fold raw receipts; 44/46 common output frames equal, the two actual verdict records differ and are retained, not normalized away. Prior Linux full fixture continued through 93 long-list frames; current cannot.
- Both clean observers reconcile raw + zero + allocation-kind words and selected sites, each exact sparse cache counter and sampled run-spine validity. They are red because actual original boundary has changed: Linux real Steps rather than success; Windows now actual stack Memory rather than former heap Memory and old observer expected near heap cap. No gate waiver.

## Actual allocation census

| Host / first max actual profile | Committed heap words | Charged external | Total logical heap | Stack high / context | Completed fold attempts | Exact cache |
|---|---:|---:|---:|---:|---:|---|
| Linux | 6,742,488 | 393,734 | 7,136,222 | 8,246,260 / 4,194,304 | 224,653 / 224,654 | all 32,768 permitted slots full, 1,689,344 store requests, 57,681,859 lookups, 224,301 hits |
| Windows | 4,192,996 | 393,734 | 4,586,730 | 2,097,086 / 131,072 | 108,768 / 108,768 | all 32,768 permitted slots full, 37,498 store requests, 2,940,222 lookups, 108,766 hits |

Linux actual Steps cost 33,554,432; original request 268,435,456 unchanged. Second observed Linux replay 6,742,356 committed, 393,734 charge; 224,647/224,648 completion, 32,768 full, 1,661,090 requests, 56,891,197 lookups and 224,301 hits. Windows both high-room repetitions exact allocations, admission and stack above context 1,966,014; only 66 remaining absolute stack words, while 3,801,878 logical heap words remain. Initial small-room actual retries at 524,075+149 external; no allocated table. Windows max Con1,226,304, Op761,376 and Elim2,205,216 words.

Previous typed fold at strict Windows refusal (358a77f9) consumed 8,388,040+502 heap and only8,274 stack above context, with 1,317,566 fresh Memo objects. This candidate removes per-tail Memo storage, demonstrating a specific heap bottleneck reduction; however, strict pass remains absent. It exposes a separate actual continuation-stack bottleneck and cache exhaustion-induced Linux step regression. Do not extrapolate partial first-case counters to full accepted result.

## Next evidence-driven changes

Reject half-full non-replacing cache as-is. Preserve fully charged reserve 393,232 words and genuine same-key checked immediate answer, consider bounded exact 8-way set lookup and replacement within previously charged maximum capacity (131,072 rows), meter initialization, refuse capacity overshoot, and retain exact refusal controls plus unchanged whole native corpus. This isolates the observed saturated-cache replay issue, not a Windows stack fix. Actual next strict bottleneck requires demand-preserving right-spine continuation representation/typed arithmetic analysis, no cap increase or uncharged storage. Existing dense candidate bd00350d remains full Linux32/32 and best measured original first completion. Raw profiles distinguish actual results from hypotheses.

## Original ZIPs (all GitHub artifact digests independently matched)

- `rattle-sparse-unary-anchor-windows-profile-51843361798.zip`: 39721 bytes; 102 original members, 101 internal SHA256 entries; SHA256 `990f51c231c6ef4620e5d288f9b09be5fa4003eca11724f0d4c640b5010604b6`
- `rattle-sparse-unary-anchor-windows-full-51843361798.zip`: 42300 bytes; 148 original members, 147 internal SHA256 entries; SHA256 `50ac6ae6e80655f7abd13ecb9dd48a680e2f091256a009d7d2cb3e9e7a51d878`
- `rattle-sparse-unary-anchor-linux-profile-51843361798.zip`: 40230 bytes; 102 original members, 101 internal SHA256 entries; SHA256 `33b1eddc093a161e844f48ed5db91a62fa2163e2659014082ec84b40c1ce3130`
- `rattle-sparse-unary-anchor-linux-full-51843361798.zip`: 42109 bytes; 148 original members, 147 internal SHA256 entries; SHA256 `0d10c3994ffe20c014fd40a2cab803a445deaf85bae94b6eec4d2783c2ce6d1e`
- `rattle-sparse-unary-anchor-windows-guards-51843361798.zip`: 6541 bytes; 8 original members, 0 internal SHA256 entries (8 independent actual guard logs); SHA256 `04f1f67268e612da8b61dbff62f4763da9647d1700c605e6346cb446a2386b7c`

Full decoded host job logs saved separately without edited outcomes. All 508 ZIP members, 496 internal SHA256 entries and all eight guard logs were checked. Formal proof not established; main untouched.
