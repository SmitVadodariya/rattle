# K31 — where the original lending call stops having a live holder

[Passing run 50847838161](https://github.com/SmitVadodariya/rattle/actions/runs/50847838161), [tested code 2b8c037](https://github.com/SmitVadodariya/rattle/commit/2b8c0374e17d30b2b25c59e9f2b1d04f0904b49e), original pinned `variants::lent → change(&mut Option<u8>)`. Artifact `17458286585`, 33,240 bytes, SHA-256 `c78f6a31a163bea292e6c1d7c3c4a5da861ee7d054457096e525af4519558999`. This base64 copy is the unmodified Actions ZIP, not a recreated fixture.

| Source moment | Live variables whose origin set contains loan 0 |
| --- | --- |
| After original source point 4 (lend) | 1 |
| Before and during the actual direct call at 5 | 1 |
| After that call; each moment of points 6, 7 and return 8 | 0 |

All 9 points × 3 phases are present for the unchanged straight-line caller. There are no hidden holders or transfers to the caller in this solver receipt. The call-origin set still includes the atom afterward, but that origin is not live: set membership alone was not a correct lifetime test. The unmodified native program and official interpreter both return 27 with no stdout. The verification is limited to this pinned original caller and ordinary callee in a disposable compiler instrument: not a new escape analysis, portable borrowing capability, target ABI, or full compiler correctness theorem. Main and upstream remain unchanged.

**Reproduce:** in this directory run `python3 replay.py moment-receipt.zip.b64`. It verifies the archive's digest and contents, exactly 27 moment coordinates and holder transition, and rejects five deliberate local corruptions. The original CI additionally rejects three receipt mutations and preserves the K30 ordinary-call controls and raw trace. [Same-admission basis](../../k30/evidence/README.md).
