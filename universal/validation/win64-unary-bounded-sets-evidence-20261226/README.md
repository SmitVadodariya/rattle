# Strict exact bounded-set cache repair: Linux actual completion, Windows pending

[Candidate 7098f438c5bbbedc54748eb3fd8a187c13d131b2](https://github.com/SmitVadodariya/rattle/blob/7098f438c5bbbedc54748eb3fd8a187c13d131b2/universal/validation/win64-unary-bounded-sets-20261226.md), native [51844566574](https://github.com/SmitVadodariya/rattle/actions/runs/51844566574), Linux160282884027 completed success. Windows160282884291 in progress at this intermediate checkpoint, not claimed. Original overall256MiB, Windows8,388,608-word heap and2,097,152-word stack policy, original step bounds and unchanged corpus assertions intact. Main2cc62e4 unchanged; no strict promotion.

Linux all28 ordinary tests,4 cheap,2 typed native,2 independent plain,2 independent always-lowered, all32 unchanged native corpus and 93 long-list frames plus15 shared-hypothesis frames accepted. All six native profile records reconcile actual allocation, selected HYP, active inner run spine and exact unchanged outputs. Original fixture SHA25670c1e1af0a2a3e089c54ad214e3f9d6cf2c46bcdd05117dd8c87325fe6cf8462. All108 inputs and108 open states match preceding typed full native receipt byte-for-byte;102/108 raw output frames match, six exact original positive/negative verdict records have unchanged yes/BoundaryMismatch meaning with differing resource counters, preserved as actual bytes. No substitution.

| Completed original positive variant | Heap in words | Charged external | Combined logical | Stack above context | Actual folds |
|---|---:|---:|---:|---:|---:|
| 1 |9,900,063|393,758|10,293,821|5,408,185|299,999/299,999|
| 2 |4,500,072|393,752|4,893,824|1,808,196|99,999/99,999|
| 3 |5,700,066|393,898|6,093,964|1,808,196|99,999/99,999|

Actual initial positive profile cache capacity131,072, occupancy37,487 with37,505/37,505 accepted requests;6,000,111 lookup attempts,299,981 hits. Negative repeat 37,480/37,500,5,999,951 lookups and299,981 hits. Earlier exact non-replacing candidate d16c6553 had saturated32,768 rows, over57,681,859 lookups and failed Steps before first case. This restores the full original Linux success under the unchanged step limit with actual first positive cost4,659,830 (ordinary charged total wire125,550,512), first negative4,661,212. Occupancy counters denote current exact keys; accepted requests include duplicates/replacements. Other two cases each99,981 hits and12,498/12,498 requested anchor storage,1,999,887 lookups, capacity131,072 and occupancy12,498, same conservative exact reserve393,232.

First complete total still exceeds the Windows logical heap cap by1,905,213 words and stack above context separately far exceeds actual Windows available1,966,080; last two Linux measurements fit nominal caps but native Windows remains unverified. Relative to prior typed per-tail Memo candidate20a3d809, first actual total22,224,809→10,293,821 (53.68% decrease); second7,294,168→4,893,824 (32.91%); third8,494,308→6,093,964 (28.26%). Relative to prior dense best first committed10,902,477, the new logical total is lower even including conservative external byte charge; stack grows compared with dense (2,842,159 above context). Cache saturation resolved on actual Linux, not full strict problem. Next must independently instrument and resolve suspended outer frame stack and heap composition; no limits changed or unsafe omitted frames. Await real Windows completion before next runtime candidate.

## Exact original raw Linux receipts

- `rattle-unary-bounded-sets-linux-full-51844566574.zip` 75737 bytes; 336 ZIP paths and 335 verified internal SHA256 entries; SHA256 `1761d3f9eeff9b3c8396c09e83e498bac3a3622e3e9a341a158a9de5c117397f`.
- `rattle-unary-bounded-sets-linux-profile-51844566574.zip` 76246 bytes; 290 ZIP paths and 289 verified internal SHA256 entries; SHA256 `a5f495f4b85fe921cb2ea501a0f7a5479be5cabb8919dafa4d7c6244802f8266`.

626 exact ZIP paths and624 manifest entries checked with original GitHub digest, complete actual Linux CI decoded log preserved separately. Windows to be appended after gate. Not a full strict pass or compiler proof.
