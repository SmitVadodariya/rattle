# Engineering archive map and replay

This is a **public** source and evidence archive. It does not include a complete chat transcript or private attachments. No chat, account records, credentials, or unrelated files belong here.

| Record | Where it lives | How to interpret it |
| --- | --- | --- |
| Thor engineering, bootstrap commands and Windows remediation | [Universal handoff](https://github.com/SmitVadodariya/rattle/blob/universal/baseline/universal/HANDOFF.md) | Git source, observations and acceptance gaps; CI logs linked from it can expire. |
| Independent experiments and tests | [Research index](https://github.com/SmitVadodariya/rattle/blob/universal/independent-research/universal/RESEARCH-INDEX.md), [code](https://github.com/SmitVadodariya/rattle/tree/universal/independent-research/universal/research), [fixtures](https://github.com/SmitVadodariya/rattle/tree/universal/independent-research/universal/fixtures) | Standalone evidence; it is not generated output of the Rattle compiler unless the evidence says so. The scalar fixture/comparator is not yet an end-to-end compiler result. |
| Research output, shell logs, binaries and inputs | [Repository releases](https://github.com/SmitVadodariya/rattle/releases) and [pinned index](ARCHIVE-INDEX.json) | Separately stored release assets, not Git blobs. Normal Git clones do not fetch them. Latest indexed release: `research-evidence-50463409424-1`. |
| Short-lived CI outputs | [Actions](https://github.com/SmitVadodariya/rattle/actions) | The independent workflow's artifacts are configured for 90 days and do not replace the release. |
| Conversation and private artifacts | Owner’s ChatGPT/Library or a separate owner-private archive | Neither the transcript nor the complete set of historical private attachments is in the public fork. |

## Read-only archive verifier

The verifier downloads only the two already public assets for each pinned release; it does not republish them or execute archived code. It checks the API-recorded sizes and digests, the archive checksum, checksum coverage of all regular files, source revision, run and attempt, and research source hashes against Git's pinned commit. It reads archive members without unpacking them. A matching digest is integrity evidence, not a proof the archived executable implements any target semantics.

```sh
git clone --bare --no-tags --single-branch --branch universal/independent-research https://github.com/SmitVadodariya/rattle.git research.git
mkdir -p downloaded/research-evidence-50463409424-1
gh release download research-evidence-50463409424-1 --repo SmitVadodariya/rattle \
  --pattern 'evidence.tar.gz*' --dir downloaded/research-evidence-50463409424-1
python3 universal/tools/verify-research-evidence.py \
  universal/ARCHIVE-INDEX.json downloaded research.git research-evidence-50463409424-1
```

This index is a point-in-time snapshot. For each new public research milestone, add its source SHA, run ID, attempt, verdict and release digest after checking the published release; log missing historical output as missing, not recovered. Carry the original inputs, assembly, outputs, commands, tool versions and negative controls when available. Do not call old log links durable storage. Keep a short bounded compiler-run receipt in Git after each completed engineering run, with no full transcript or credentials.

## Open remediation

- The 040 comparator fixture has standalone self-checks, but has not been run on a Rattle-produced executable. Archive source, Bazel command, actual executable digest, output and independent comparison after an end-to-end run is possible.
- Research CI copies native output into its release on native job success. A failed native job's partial outputs are not guaranteed to survive artifact expiry. Preserve available failed-run evidence with its failure status, not as a pass. The research branch owner should make that CI change; this read-only verifier does not replace their publisher.
- Thor's extended Stage 1 experiment keeps logs in Actions while running. Add its bounded receipt only after the job terminates; no extension, restart or compiler change is part of this archive verifier.
- Windows has three checked-out path blockers remaining. The inline AnTT module test was synthetic; no full vendored Mathlib re-export or Cubical regeneration equivalence was established.
