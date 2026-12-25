# Strict additive-fold candidate 1: leave off main

[Native CI 51851706615](https://github.com/SmitVadodariya/rattle/actions/runs/51851706615), source `dc7a3dc46f200ebe8d5bec654bb4099cce41e2ae`. Windows terminal status **failure**, Ubuntu **success**. Original unchanged assertions digest `70c1e1af0a2a3e089c54ad214e3f9d6cf2c46bcdd05117dd8c87325fe6cf8462`; original 256 MiB policy and limits untouched. Both native unit/cheap and normal typed tests passed; independent Linux plain and always-lowered typed oracles passed. All eight Windows resource/recovery logs contain a passing actual test. The extra seven expected typed verdicts establish small-case behavior, **not activation of the new fast path on the large original fixture**.

* Windows: unchanged corpus **31/32, 0 skipped**; hypothesis passed with 15 wire frames, long-list failed with 31. Both original and profiled long-list exited 101. Heap 4,192,996/8,388,608; stack 2,097,086/2,097,152. Still the same refusal.
* Linux: unchanged corpus **32/32, 0 skipped**; hypothesis 15, long-list 93; original and profiled long-list exited 0. Largest recorded stack 9,602,489 and heap 9,900,111. No observed stack improvement on the actual fixture.
* Diagnosis: this candidate demands zero flags on both root and case closure. The [previous exact operand archive](https://github.com/SmitVadodariya/rattle/tree/804c6c0c55c5227912d1aeebd3eb2c900b7274ff/universal/validation/win64-native-addition-operands-20261226) identifies Windows Cases 327891 as the waiting additive recurrence. Its source HYP records report `case_closed=0` (defined by the instrument as `cases.flags()==0`), whereas the length Cases 327850 reports 1. This blocks this particular fast path before its method recognizer. This flag alone does not establish which bit is set; a measured follow-up must distinguish term variables, atoms and symbol state. Do not drop all guards. Never share a symbol-sensitive normal form across held environments.

The five original CI ZIPs preserve 884 members and 872 internal SHA-256 entries. The remaining eight native resource logs were preserved in their original ZIP with its GitHub-recorded outer digest; that original archive has no internal manifest. Readbacks are byte-for-byte. CI’s real accepted/refused cases and all their recorded I/O are in the nested ZIPs.

| Original artifact | Bytes | SHA-256 |
|---|---:|---|
| `win64-public-admission-51851706615-1.zip` | 6541 | `3205b59078c181488e8fe2d74634153780e2d1f99348151c378b0ff6e327e1b8` |
| `iterative-additive-right-fold-census-windows-2025-51851706615-1.zip` | 39745 | `c7bd2678f696c11e96c57130d42e8468cebec6448d7ea9a69d303912e47bbc5f` |
| `judge-remaining-windows-2025-51851706615-1.zip` | 42294 | `b598e2f773a884adff9234547700ded3a21e2abb9bcb572c2c115d1d0fb7aaf2` |
| `judge-remaining-ubuntu-24.04-51851706615-1.zip` | 75743 | `8d79282ad23b650517ed7ec732f49a29728ff8997baefb3c26b9fd59813f81d9` |
| `iterative-additive-right-fold-census-ubuntu-24.04-51851706615-1.zip` | 76257 | `0e53bb8e2204fce8382acf924279666a2c084e1efc65dd0c64cf15f6ec4a2e08` |
