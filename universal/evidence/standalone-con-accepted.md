# Windows-compatible real Names.Con: scoped performance gate passed

Use the separate-file encoding rather than the earlier inline candidate for this namespace. The source was **not merged** into main or upstream. This result covers the tested vendored library and consumer, not every AnTT workload or the whole Windows compiler.

## Exact source and three gates

1. [Candidate commit](https://github.com/SmitVadodariya/rattle/commit/27433c215e99e057d0e3c0a7f1b151be4fd40fb3) restores the unmodified Names index (Git blob `8dccf2dfe5ca7b44da27db8a589aaa7f01576c60`) and the independent, byte-identical original Con module (`decbbdc297cf43fa4b9ae85b0c9f3ff61d446163`) under the reversible spelling `Names/__antt_win__.Con.antt`. The public AnTT name remains `Names.Con`.
2. On [native Windows/MSVC](https://github.com/SmitVadodariya/rattle/actions/runs/50613240768/job/156174152436), standard Git checkout preserved NTFS protections and real symlinks, checked the two original blob IDs, found no tracked differences, and ran the native leaf encoding regression. On [Linux](https://github.com/SmitVadodariya/rattle/actions/runs/50613240768/job/156174152683), all 18 selected project resolver tests passed; genuine legacy/encoded duplicates were refused and identity was checked both ways.
3. [Full corrected ABBA run](https://github.com/SmitVadodariya/rattle/actions/runs/50615024084/job/156179758532) verified that its entire AnTT source tree was identical to the pinned checker build, checked the downloaded ZIP and executable independently, then ran the four measurements below. The checker archive SHA-256 is `0365b1e06e4be60143757e80f740466331929b1b82a04f1ddc208362c89560bc`, Linux executable SHA-256 `b27f0c689a3b11dd41bf8e8fb4dde033476bb4511054896ce0c1aa3d43d52582`. The initial benchmark harness incorrectly requested the type of a constructor with `antt type`; its actual baseline passed but it produced **no comparison**. The corrected check uses `antt print` to compare real kernel declarations, not help/diagnostic text.

| Order | Physical layout | Cold positive wall seconds | Peak child RSS, KiB |
| --- | --- | ---: | ---: |
| 1 | legacy | 266.39 | 3491296 |
| 2 | encoded | 264.33 | 3498580 |
| 3 | encoded | 266.53 | 3481784 |
| 4 | legacy | 272.87 | 3490520 |

Medians: legacy **269.63 s** and **3490908 KiB**; encoded **265.43 s** and **3490182 KiB**. Ratios **0.984× wall; 1.000× peak RSS**, within the predeclared limits 1.50× wall and 1.25× RSS. Two samples per representation over one paired runner do not prove that encoded is faster generally. They do show that this fixture did not repeat the source-inline regression (earlier 257.59→856.44 s and 3,478,832→9,038,856 KiB).

Every positive started with an empty AnTT cache, admitted the real direct and nested reexports and adjacent names, reported **2,945** imports freshly elaborated and **0 holes / 0 rejected**; the probe itself is a file of reexports, not 184,343 new declarations. Each negative exited 1 with the expected unknown-name diagnostic. Each of the following printed kernel declarations yielded one exact SHA-256 on **all four runs**:

- `Con`: `3f8997d93a7739a6a33235c99f66b10e36d2b28c620ef1197a2aa835d157706a`
- `comap`: `5d1a012ccf6b89cec71ae5126470a381f8a3ed19e24d7212447df10dbe2fa849`
- `unwrap`: `8a6e0ffbed8427a3c89ba9b434deaf44d067a63337b68b7869f8be7ab128f7a4`

## Durable evidence

- [Original 12,363-byte Actions ZIP copied byte-for-byte into Git](./standalone-con-50615024084.zip), SHA-256 `651ea5775d9f2eedd422d722d13d0198e494c90faecb4e811d7367370474a3bb`, [original artifact 17362267780](https://github.com/SmitVadodariya/rattle/actions/runs/50615024084/artifacts/17362267780). Contains four cold logs, twelve named-declaration logs, and report.json.
- [Readable measurements and per-declaration digests](./standalone-con-50615024084.json).
- For independent-judge work, see the [five required gates](https://github.com/SmitVadodariya/rattle/blob/32361a95bed8bbb10134c9a4cdaa01c23c585793/universal/evidence/windows-judge-port-acceptance.md). AnTT source resolution is independent of that still-open Windows kernel boundary.
