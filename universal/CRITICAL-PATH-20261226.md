# Rattle: open acceptance gates, 26 December 2026

**Decision:** Keep the verified release unchanged. The full compiler theorem is neither complete nor ready to rerun. A successful syntax checkpoint and a successful constrained Windows test answer different questions from compiler verification. This is a documentation-only handoff. No CI job, paid resource, upstream change, or new compiler result is asserted.

## Criticality and next admissible result

| Priority | Pending | What will actually close it |
|---|---|---|
| Critical: full-proof inputs | Complete independently derived reference listing at source `3237c1496bb7566637d2bacf51c67d8c984d4e56`; exact verified-program MIR and main identity; original ordered proof material and matching declared checker actions and tools. | Verify actual matching bytes and dependency closure. The source audit, bootstrap executable, prefix archives, possible cache names, or hashes alone are not the missing material. The old listing timed out after 280 minutes (exit 124); no evidence establishes OOM. |
| Critical: full-proof execution, dependent on inputs | Suitable authorized zero-cost host, documented actual available RAM/disk and sufficient uninterrupted runtime; then original final checker acceptance. | Record actual peak/cgroup memory, disk and output, successful original kernel runs, no axioms and exact final theorem statement. Upstream's approximately 41 GB is a reported observation; 48 GiB/180 GB is a planning target, not a measured minimum. No eligible host verified in this audit. Do not allocate a machine on the strength of a generous advertised duration alone. |
| High: accept or reject syntax publication as a replacement | Version 1 repeats its own output exactly but does not reproduce the historical declaration order. The stock exact-byte gate remains red. | Keep the two protocols separate. Any candidate seeking historical compatibility must pass the original comparator on unchanged inputs. Broader acceptance would need separate downstream evidence; it cannot be inferred from a matching set of declarations. A 16.9% shorter cold two-worker syntax fixture does not establish whole-compiler speed. |
| High: integrated strict Windows release | Isolated strict 256 MiB and released 768 MiB results do not establish the integrated release under both profiles. An integration attempt had unresolved assertions and a later refinement reached 31/32. | Keep main's known 768 MiB baseline. Require the unchanged native original matrix and independent resource/recovery observations together on the **same** candidate before proposing a promotion. Held work remains held; no change to the caps. |
| Medium: checkpoint durability | Actual controlled stop after publication 31/63 and restart passed. Mid-write/process-loss durability is not established, and is not a theorem prerequisite. | Keep graceful-resume and arbitrary-interruption claims distinct. Preserve the existing checkpoint/receipt; do not count it twice or relabel it as crash recovery. |
| Separate roadmap: general ports | Native ARM64, physical RV64 and Wasm evidence is bounded to specific programs. It does not establish three complete compiler ports. | Maintain program-by-program provenance, native/emulated distinction and known semantic boundaries. The K53 target hold remains in force; no alternate route or run in this audit. |

**Closed, do not repeat:** [1,317/1,317 original direct source files, three additional claim records and 29 symlinks](https://github.com/SmitVadodariya/rattle/blob/c3e8e75524862ed994e965633ac51e528855cc58/universal/evidence/reference-listing-51814020259/claim-source-acquisition/full-source-run-51896271979/README.md); [63 official syntax results after restoring the first 31 published results and publishing the last 32](https://github.com/SmitVadodariya/rattle/blob/c3e8e75524862ed994e965633ac51e528855cc58/universal/evidence/ordered-syntax-publication-v1/actual-graceful-partial-51939154183/README.md). This verified 660 new-protocol semantic records; 659 historical non-index records match. [Historical comparison](https://github.com/SmitVadodariya/rattle/blob/38a00fd95f6150664628a9e70c869b90823b3639/universal/evidence/ordered-syntax-publication-v1/actual-full-syntax-51935778010/README.md): 122/126 declaration positions differ, starting at line 3, though the same set of raw declarations is present.

## Independent inventory and consistency check

At this snapshot the fork's GitHub Actions API listed **687 distinct artifacts**, seven pages, none marked expired. I reviewed the names and run identities; I did not read the payloads of all 687. For the following five priority artifacts I compared current provider IDs, sizes and SHA-256 fields with the pinned original research receipts and checked they were still unexpired. **5/5 matched.** This is a fresh metadata-to-receipt comparison, not a second download of the raw bytes.

| Actions artifact ID | Bytes | SHA-256 | Scope |
|---|---:|---|---|
| 17909035685 | 3497817 | `9f314035028df199d8fe3cf00a96741f1c720443a31efd6dbd0b3f5760575acb` | 31/63 published checkpoint |
| 17909130417 | 3901710 | `84317447c2ef82905a74aaa26f4b113823dfb417a475ce5aefa499637ecf3a74` | restored 63/63 syntax work |
| 17909185187 | 217356 | `6522ed8750ba2d6533e3158494ca6d9df91e456fd4aca0c6c73e81b7166038ad` | original graceful-recovery receipt |
| 17872629590 | 26331515 | `7e4f461968110c4f51e18db7f11852c17668647e93156459d82ae1c2efd8912a` | timed-out listing: bootstrap and three generated source files, not a finished listing |
| 17891961619 | 3183006 | `0647d0a5d15f4d4461aba25e6e2c1e7ee9c6f0be7d72e0ff75b9068e650c3912` | direct claim sources, not generated proof material |

The [listing archive readback](https://github.com/SmitVadodariya/rattle/blob/c3e8e75524862ed994e965633ac51e528855cc58/universal/evidence/reference-listing-51814020259/README.md) identifies precisely what survived. Its 26,331,515-byte upload contains neither the finished listing nor final MIR. The [cache inventory](https://github.com/SmitVadodariya/rattle/blob/c3e8e75524862ed994e965633ac51e528855cc58/universal/evidence/reference-listing-51814020259/proof-cache-acquisition/README.md) maps 753 **possible** paths for a pinned 190-crate closure; these are not 753 required, validated or missing directories. Actual selected cache contents must come from the original build. The fork lists 35 evidence releases whose own descriptions say they are not formal proofs or compiler releases. The public upstream release collection returned zero entries. These scoped checks did not establish a complete matching, reusable proof bundle; they are not a claim that no such private build exists.

### Replay (read-only, no build)

```sh
gh api --paginate 'repos/SmitVadodariya/rattle/actions/artifacts?per_page=100' \
  --jq '.artifacts[] | [.id,.workflow_run.id,.expired,.size_in_bytes,.digest,.name] | @tsv' > artifacts.tsv
cut -f1 artifacts.tsv | sort -u | wc -l
awk -F '\t' '$1 == "17909035685" || $1 == "17909130417" || $1 == "17909185187" || $1 == "17872629590" || $1 == "17891961619"' artifacts.tsv
gh api --paginate 'repos/SmitVadodariya/rattle/releases?per_page=100' --jq '.[] | [.tag_name,.body] | @tsv'
gh api --paginate 'repos/anthropics/rattle/releases?per_page=100' --jq '.[].tag_name'
```

Counts, availability and retention are time-sensitive. The Git receipts and content digests above are the durable comparison keys. Do not treat a matching artifact name as evidence of its contents.

**Other primary records:** [full-checker resource plan](https://github.com/SmitVadodariya/rattle/blob/97c72a206e5f440ecfc919759101173302984773/universal/FORMAL-CHECKER-RESOURCE-PLAN-20261226.md) · [isolated strict Windows receipt](https://github.com/SmitVadodariya/rattle/blob/d8c7b88382e8f639cab6cf82d193f17654f40354/universal/validation/win64-strict-typed-additive-20261226/README.md) · [combined candidate](https://github.com/SmitVadodariya/rattle/blob/8c8defe6d80a30af8da1a939502916456c383010/universal/validation/win64-integrated-dual-profile-20261226/README.md) · [later 31/32 result](https://github.com/SmitVadodariya/rattle/blob/94870e8f9c7fec80d8c7a84528f5f093b4212a56/universal/validation/win64-read-before-closed-fold-20261226/README.md) · [portable-program and release boundaries](https://github.com/SmitVadodariya/rattle/blob/7a530bc443b57ba8f8793d80cf4957c9609db5c8/universal/RESEARCH-STATUS-20261226.md).
