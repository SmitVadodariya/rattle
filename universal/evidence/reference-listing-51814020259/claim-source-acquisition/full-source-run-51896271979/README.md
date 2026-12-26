# Direct claim-source file verification: PASS

[Successful CI run 51896271979](https://github.com/SmitVadodariya/rattle/actions/runs/51896271979), [job 160449061207](https://github.com/SmitVadodariya/rattle/actions/runs/51896271979/job/160449061207). [Exact executed workflow](https://github.com/SmitVadodariya/rattle/blob/4822d327a3f41f36a3b22b6bfb936b9e110fef98/.github/workflows/reference-claim-source-provenance.yml) on free Ubuntu 24.04 with a 12-minute job ceiling. Source SHA `3237c1496bb7566637d2bacf51c67d8c984d4e56`, tree `9493ee9075eac51400db09d3dbdb5c37357a0a0f`; direct source manifest and exact prior verifier at `1e81dfbae1e0f14e978cc518c4acccebb34368e2`.

| Check | Verified result |
| --- | --- |
| Actual original direct copied files | 1,317/1,317, 11,293,567 bytes |
| Original symbolic link text and selected actual target files | 29/29 |
| Actual copied original claim and two fixed Claim layout files | 3/3 |
| Prepared direct source files accepted by existing verifier | 1,320/1,320, 11,294,502 bytes |
| Original source-only ZIP | 3,260,879 bytes; SHA-256 `55f2d5e967ee5d4d01d2b92694addaab6f093f16ca649d0ff924691be79164f3` |
| Actual provider artifact ZIP | 3,183,006 bytes; SHA-256 `0647d0a5d15f4d4461aba25e6e2c1e7ee9c6f0be7d72e0ff75b9068e650c3912` |
| Actual generated JSON receipt | 341,743 bytes; SHA-256 `f31c628ea5d5f660bd2063404083afca32e1ddfb79a81bdf12c70dc29a3e8a2e` |

The workflow checked pinned original source membership and copied the original bytes of ordinary claim source files directly, including dereferenced links. It ran the existing direct source-file verifier without changing its acceptance criterion, and made a new narrowly scoped archive from the actual pinned checkout. No original project script, checker, or compiler was executed. No binary from the previous large Library backup was used.

**Independent downloaded-byte readback:** The actual provider ZIP was separately materialized in an authorized environment. Its two outer members and all 1,320 inner source members passed CRC and independently recomputed hashes. Every source member's exact path, length and Git blob ID agrees with the separately retained pinned source manifest (1,317 original direct files plus three Claim source records), and every member's SHA-256 agrees with the actual CI receipt. All 29 raw link strings, link blob IDs, resolved paths and target blob IDs match the earlier original Git records. The ordered aggregate SHA-256, formed over each lexically ordered relative prepared file path (without `source/`), NUL, decimal byte length, NUL, lowercase SHA-256 and LF, is `bb2cd21cf15305e0c63b8c58bdf004991279c867e63db6de284aad9d72fa76d0`.

[Download the original source-only artifact (requires GitHub sign-in)](https://github.com/SmitVadodariya/rattle/actions/runs/51896271979/artifacts/17891961619). Original provider retention through 2027-01-02 04:24 UTC. The new source-only archive is far below the previous transfer limit. This folder retains [the exact original CI receipt](receipt-original.json) with all member/links records, [independent readback](independent-readback.json), [provider metadata](provider-artifact.json) and [selected raw job receipt lines](provider-checkpoint.log). The original source bodies remain available at the pinned public source revision; this is not a copy of any private files.

**Scope limit:** Direct source-file provenance is now complete. This does not verify the generated project mounts/JSON or transitive libraries, does not supply a full reference listing or generated proof-cache chain, and does not establish a compiler theorem. The full check remains pending. No production baseline was changed.
