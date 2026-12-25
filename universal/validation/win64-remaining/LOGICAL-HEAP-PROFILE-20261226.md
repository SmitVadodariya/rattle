# Strict Judge logical heap allocation census — 2026-12-26

This **observation-only** branch is based on exact strict-memory candidate
135b3b21a2999787155db6044639073b5a54d6e8, not the 768 MiB compatibility
baseline. The original unchanged 300,000-cell long-list recorded
8,388,294/8,388,608 committed heap words on Windows with 157,155,328 bytes of
managed backing available. Linux passed the first variant with 20,531,245
heap words and 5,408,173 evaluation stack words above context; those resources
must both be reduced. Previous raw receipts are preserved at
f3287f0680ff4b43946e4880646d14cc1bcb6e23.

The new script runs the exact original named fixture before applying a
disposable diagnostic overlay. The fixture's original assertions are
SHA-256 checked. The overlay uses only fixed-size counters for fresh-object
metadata and parts by Kind, first/other memo-table hits, raw and zero words,
and additionally records existing stack/context and external-charge numbers.
It reconciles the committed total against the actual bump-pointer at every
captured successful/refused task. All actual input/output frames, native
toolchain, original baseline, actual profiled log, exact overlay diff and
checksums are retained. Static counters cannot determine true liveness;
allocation totals will guide a separate semantic work-set reduction candidate.

No allocator, memory cap, logical heap maximum, machine code semantics,
fixture, oracle, result assertion, or production file is changed by this
commit. A successful census means the original Linux success and Windows
Memory refusal were reproduced with consistent accounting; it is not a fix.
The tagged result is deliberately not a test of all 32 Judge cases, nor a
full compiler theorem. A subsequent candidate must pass the unchanged
original full suites and ordinary/recovery/resource checks before promotion.
