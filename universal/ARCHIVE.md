# Engineering archive map and replay

> **Current project status and all workstreams:** [Engineering status, evidence and restart handbook](ENGINEERING-HANDBOOK.md). This map below preserves its earlier archive/replay snapshot; use the handbook for the later 040, bootstrap, Windows and proof results.

This is a **public** source and evidence archive. It does not include a complete chat transcript or private attachments. No chat, account records, credentials, or unrelated files belong here.

| Record | Where it lives | How to interpret it |
| --- | --- | --- |
| Thor engineering, bootstrap commands and Windows remediation | [Universal handoff](https://github.com/SmitVadodariya/rattle/blob/universal/baseline/universal/HANDOFF.md) | Git source, observations and acceptance gaps; CI logs linked from it can expire. |
| Independent experiments and tests | [Research index](https://github.com/SmitVadodariya/rattle/blob/universal/independent-research/universal/RESEARCH-INDEX.md), [code](https://github.com/SmitVadodariya/rattle/tree/universal/independent-research/universal/research), [fixtures](https://github.com/SmitVadodariya/rattle/tree/universal/independent-research/universal/fixtures) | Standalone evidence; it is not generated output of the Rattle compiler unless the evidence says so. The scalar fixture/comparator is not yet an end-to-end compiler result. |
| Research output, shell logs, binaries and inputs | [Repository releases](https://github.com/SmitVadodariya/rattle/releases) and [pinned index](ARCHIVE-INDEX.json) | Separately stored release assets, not Git blobs. Normal Git clones do not fetch them. Latest indexed release: `research-evidence-50463409424-1`. |
| Short-lived CI outputs | [Actions](https://github.com/SmitVadodariya/rattle/actions) | The independent workflow's artifacts are configured for 90 days and do not replace the release. |
| Conversation and private artifacts | Owner’s ChatGPT/Library or a separate owner-private archive | Neither the transcript nor the complete set of historical private attachments is in the public fork. |

The [per-output functional validation matrix](FUNCTIONAL-VALIDATION.md) separates reproduced tests, independently rechecked values and compiler/proof work that remains blocked.

## Read-only archive verifier

The verifier downloads only the two already public assets for each pinned release; it does not republish them or execute archived code. It checks API-recorded sizes and digests, outer archive checksum, source revision, run and attempt, and research source hashes against Git's pinned commit. Thirteen releases also carry full member checksum inventories. Six older releases were created before that inventory existed; they are explicitly classified as legacy with outer and source checks only. It reads archive members without unpacking them. A matching digest is integrity evidence, not a proof the archived executable implements any target semantics.

```sh
git clone --bare --no-tags --single-branch --branch universal/independent-research https://github.com/SmitVadodariya/rattle.git research.git
mkdir -p downloaded/research-evidence-50463409424-1
gh release download research-evidence-50463409424-1 --repo SmitVadodariya/rattle \
  --pattern 'evidence.tar.gz*' --dir downloaded/research-evidence-50463409424-1
python3 universal/tools/verify-research-evidence.py \
  universal/ARCHIVE-INDEX.json downloaded research.git research-evidence-50463409424-1
```

This index is a point-in-time snapshot. For each new public research milestone, add its source SHA, run ID, attempt, verdict and release digest after checking the published release; log missing historical output as missing, not recovered. Carry the original inputs, assembly, outputs, commands, tool versions and negative controls when available. Do not call old log links durable storage. Keep a short bounded compiler-run receipt in Git after each completed engineering run, with no full transcript or credentials.

## Verified readback

[Verification run 50463767145](https://github.com/SmitVadodariya/rattle/actions/runs/50463767145/job/155709060524) successfully downloaded and checked all 19 pinned releases against the Git source recorded in their manifests. Thirteen passed per-member checks; the six legacy releases passed outer and source integrity checks only. As a negative control, the job changed one byte in its own downloaded copy and rejected it before archive inspection. No archived executable was run. The earlier strict run was useful: it revealed the historical absence of member lists rather than silently assuming older formats offered the same guarantees.

## Recovered publication failures

Runs `50460134768` and `50460171583` completed their test job but failed release publication with HTTP 403. Their exact archived ZIPs were later recovered by [run 50460309453](https://github.com/SmitVadodariya/rattle/actions/runs/50460309453/job/155698392491). That job verified the original Actions artifact SHA-256 values, then checked the embedded ZIPs after downloading the [public recovery release](https://github.com/SmitVadodariya/rattle/releases/tag/research-evidence-50460309453-1). Do not rerun or reupload those two just to remediate publication.

## Open remediation

- The 040 comparator fixture has standalone self-checks, but has not been run on a Rattle-produced executable. Archive source, Bazel command, actual executable digest, output and independent comparison after an end-to-end run is possible.
- Research CI copies native output into its release on native job success. A failed native job's partial outputs are not guaranteed to survive artifact expiry. Preserve available failed-run evidence with its failure status, not as a pass. The research branch owner should make that CI change; this read-only verifier does not replace their publisher.
- Thor's extended Stage 1 experiment keeps logs in Actions while running. Add its bounded receipt only after the job terminates; no extension, restart or compiler change is part of this archive verifier.
- Windows has three checked-out path blockers remaining. The inline AnTT module test was synthetic; no full vendored Mathlib re-export or Cubical regeneration equivalence was established.
