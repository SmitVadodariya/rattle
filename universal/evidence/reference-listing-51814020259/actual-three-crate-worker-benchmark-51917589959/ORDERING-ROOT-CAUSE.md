# Why the reference module index changes between rebuilds

**Decision:** Preserve the existing byte-for-byte acceptance rule. Identify this as a build-index ordering issue, not a compiler result or a successful new reference. Record a deterministic-generation design here for review; it has not been implemented or tested. The diagnosis used existing records only.

## What the source does

At the [pinned producer revision](https://github.com/SmitVadodariya/rattle/tree/3237c1496bb7566637d2bacf51c67d8c984d4e56), [the stage-0 driver](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/reference/stage0/stage0.sh#L72-L112) walks sorted source paths, builds per-crate syntax task lists, and sends their names to the worker pool in C lexical order. Task *input* enumeration is already ordered. It is the *publication* of module declarations that is not:

1. On a clean task, [evaluate/define](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap/modules.sh#L7-L29) publishes the temporary Step module, invokes the normalizer, then [step](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/reference/stage0/stage0.sh#L61-L66) publishes the result module. Each define atomically renames the individual module file but appends its declaration directly to the single shared src/Lib.antt after a grep check.
2. [The pool](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap/modules.sh#L31-L41) starts tasks concurrently with more than one worker and sequentially with one. There is no ordering coordinator between workers writing the common index. A mutual-exclusion lock alone would not choose which declaration comes first.
3. The [historical index and benchmark receipts](https://github.com/SmitVadodariya/rattle/tree/2905b8ebe0ad47651a33ed86c97076fb3ea03186/universal/evidence/reference-listing-51814020259/actual-three-crate-worker-benchmark-51917589959) retain introductions in different orders. The historical first four names were StepSyntax100_access, StepSyntax100_core, Syntax100_access, Syntax100_core. A clean serial producer must finish Syntax100_access before starting StepSyntax100_core. More time cannot make the serial ordering match that history.

## Cross-check: prediction across the entire first phase

The historical syntax prefix contains 63 distinct result names and exactly their 63 Step partners. Every historical Step precedes its own result. Starting with only those task identities, taking the task input order from the source, and emitting each task's Step immediately before its result predicts the exact SHA-256 of **both** clean serial trials. This is a diagnosis of the serialized producer, not a rule for rewriting output. The prediction differs from the historical file in 111 of 126 positions.

| Syntax prefix | SHA-256 of original bytes (including final newline) | First difference from history | Positions different |
| --- | --- | ---: | ---: |
| Historical | d8a5b04b6676742f434ed6c7ee49c3469db4714f78e917721ee306193a1da497 | - | 0 |
| Predicted serial; observed in trials 1 and 4 | 206c05c330cfacd84e129f4b624e3b566f85bb806e8e1086664f5b02876df931 | 2 | 111 |
| Trial 2 (two workers) | a44ed73698ba9571e73ca23c6664051ad3851ff53edd1e102f595477c3da1d1a | 46 | 8 |
| Trial 3 (two workers) | 8468ea1bef389f516ae20f700d88f6d96f4b16c3b6c6fdee2912340840ddc7d1 | 46 | 4 |

To reproduce the prediction from the historical file in this directory, without starting any build:

```python
from hashlib import sha256
from pathlib import Path

lines = Path("historical-Lib.antt").read_bytes().splitlines(keepends=True)[:126]
names = sorted(line[len(b"pub mod "):-1] for line in lines
               if line.startswith(b"pub mod Syntax") and line.endswith(b"\n"))
assert len(names) == len(set(names)) == 63
predicted = [b"pub mod " + prefix + name + b"\n"
             for name in names for prefix in (b"Step", b"")]
assert sorted(lines) == sorted(predicted)  # diagnostic only, not acceptance
assert sum(a != b for a, b in zip(lines, predicted)) == 111
print(sha256(b"".join(lines)).hexdigest())
print(sha256(b"".join(predicted)).hexdigest())
```

**What is not established:** the exact process scheduling or whether retries contributed in any individual parallel run; no per-event timing trace was recorded. A complete-file mismatch is real even when line multisets match. Nothing here establishes compiler correctness, semantic equivalence across orders, a full proof, or a measured speedup under a valid exact replay.

## Permanent remediation proposed, not deployed

- **Preserve the past.** Keep the original producer, checkpoint, and raw index immutable; use the verified original checkpoint where exact historical bytes are required now. Do not replace it with a sorted or serialized rebuild. The legacy producer records one schedule, not a unique canonical historical order recoverable from a source tree alone.
- **Separate computation from publication.** Introduce an explicitly versioned generation protocol: separate ordered events for Step and result; one publisher follows an input order plan, while workers prepare modules privately and return their identity, content, and prerequisites. Publish a declaration only once, only when its actual content and prerequisites are available. Preserve visibility of Step for normalization; use a private staged resolver or a schedulable event boundary, not a worker blocked waiting for another unpublished task on a single-worker pool. Verify ordinary reads and checks before selecting a design. Do not defer all declarations until the end, rely on finish order or fill the index with placeholders.
- **Make provenance explicit.** On this already archived fixture, the historical declaration sequence can be pinned as a *replay input*, identified by digest and checked against the expected graph. That makes ordering reproducible by construction; it is not independent evidence of semantic identity. Freshly regenerated module content still needs independent exact checks. For new/unarchived graphs, define a dependency-respecting source-derived order before the first trusted run; record it, give it a new build-protocol identity, and do not advertise it as the unrecorded legacy order.
- **Resume without a second ordering race.** Record the order-plan digest, task/content receipts and last verified published prefix in a transactional checkpoint; reject missing, conflicting, unexpected, duplicate or stale identities. After interruption, restore or regenerate from validated receipts, not the order in which retry jobs happen to finish.
- **Acceptance in stages.** First demonstrate exact generation of the 126-declaration syntax prefix and matching files on independent cold one- and two-worker builds, with intentionally reversed completion order and a stop/resume during publication. A changed or missing input, byte, declaration or checkpoint must fail. Then apply the unchanged raw path/content/mode and index-byte comparisons at the names and premachine checkpoints. Keep the raw artifacts, counterexamples and first differing bytes. Only compare speed, expand the scope or consider promotion after all those gates pass. Do not modify the comparator, sort final output, copy golden modules into produced files or declare a new reference equivalent to the old one.

**Scope:** Documentation and source/receipt analysis only. No compiler edits, new execution of the benchmark, promotion, or formal-proof claim.
