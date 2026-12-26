# Direct source-claim input provenance and acquisition

## Completed: byte-addressed claim inputs, not the full verdict

* The official and fork Git APIs identify the same immutable [source revision](https://github.com/anthropics/rattle/commit/3237c1496bb7566637d2bacf51c67d8c984d4e56), root tree `9493ee9075eac51400db09d3dbdb5c37357a0a0f`. The [pinned claim list](https://github.com/anthropics/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap/recheck/claims/verified.crates) agrees with the actual original source-claim receipt.
* [Source-group index](source-group-index.json) and `mounts/*.tsv` identify the upstream directory trees and **1,317 direct copied specification, lemma and types files, 11,293,567 materialized bytes**. They follow the original claim preparation path layout and distinguish source Git blob identities from dereferenced materialized ones. All 29 symlinks resolve to tracked blobs of the pinned repository; independently checked all 29 link-text object IDs. There are no duplicate destination paths. Six optional type/decl files are present, counted among the 1,317.
* The [independent byte checks](independent-byte-checksums.json) fetched actual original `core`/`std` link-target blobs and the original program claim from the pinned repository. Python independently reproduced all **27 Git blob IDs**, 237,503 bytes. The 26 ordinary specification bodies and claim are in the original public tree, not generated verdicts. Other source-file entries refer to original Git metadata; their full local materialized bytes were not audited.
* The [actual original claim receipt](https://github.com/SmitVadodariya/rattle/blob/ea3a659aab2dadb7a129ecf9a72f9f1bac9e6ca2/universal/evidence/compiler-source-claim-50613994577-1.zip) was independently fetched and checked against its previous digest (5,279 bytes, 16 ZIP entries, CRCs and SHA-256 valid). It reports `source_claim PASS`, `kernels_requested both`, incorrect typed witness exit 1, and `compiler_satisfies_claim NOT_TESTED`. The original archived claim-cache and checker digests are **hashes only**; the payload does not contain `.oantt` files or checker binaries. The original claim source digest is also reproduced by the new byte check.

## Direct-source gate

On an already prepared, clean claim source directory (the original receipt's source folder), run:

```sh
python3 verify_claim_mounts.py /path/to/prepared/claim/source
```

The verifier independently checks direct source completeness and byte identity against the pinned tree, including the 1,317 copied files and three Claim project source files. It refuses extra or missing files inside listed source folders, symlinks, duplicate manifest paths, and hash or size differences. It does not verify project JSON, transitive library mounts, or generated checker/cache products. It does not execute a compiler or modify the input tree.

Actual test result: parsed all 1,317 direct records; all 27 original blob inputs passed and all 54 byte-alteration/truncation negatives rejected; missing-group and duplicate-record controls rejected. See [test-results.json](test-results.json). The complete materialized source-tree gate has not run; no new claim/theorem acceptance is asserted.

## Outcome of acquisition check

The public upstream release, Actions run and Actions artifact lists returned zero published records. All seven pages of the fork Actions artifact list reconciled to 674 unique records; the release list returned 35 research-evidence releases. The earlier stage-5 archive audit shows bootstrap outputs rather than the program-verdict caches; the original full-listing run failed to produce a finished listing, and the claim receipt is not a complete program proof. [Availability receipt](availability.json) records reproducible identifiers, sizes, digests and retention dates for relevant actual records. No complete official or fork ready-to-check cache-chain bundle was located. This is scoped to the visible publication metadata and audited receipts, not a claim no other source can exist. No binary download or execution attempted.

The next input gate therefore remains a successfully completed pinned reference listing, exact `compiler/cli/verified` MIR, and genuine ordered proof caches. The existing [190-crate ordered candidate inventory](../proof-cache-acquisition/README.md) applies once those original build products exist. Neither these source records nor the bootstrap binary substitute for those missing generated files.

One possible **conditional** resource route: [GitLab's Open Source Program](https://about.gitlab.com/solutions/open-source/join/) offers Ultimate access and an allocation of compute time to eligible projects. Its [Linux hosted runner table](https://docs.gitlab.com/ci/runners/hosted_runners/linux/) lists a 16-vCPU, 64-GB-memory, 200-GB-storage x86-64 class (paid-tier entitlement required). [Hosted jobs](https://docs.gitlab.com/ci/runners/hosted_runners/) have a three-hour ceiling. This is not a currently provisioned free runner; eligibility, available quota and net free disk are unverified. It may be relevant only for a suitable final verification job once exact inputs exist; the prior listing timeout alone lasted 280 minutes, so this does not resolve that failed prerequisite. No signup, mirror, contact, purchase or run.

No release promotion, failed-stage retry, checker change or target work occurred.
