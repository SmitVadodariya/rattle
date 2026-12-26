# Full-compiler proof: acquisition inventory, not a proof

**Gate:** the reference listing, exact program MIR, real ordered proof-cache set, and final two-kernel check remain unverified. This checkpoint maps what to look for on a genuine build. It does not fabricate missing inputs, change compiler code, relax comparison, retry a failed build, or promote anything to main.

## What was checked

The [archived source audit](https://github.com/SmitVadodariya/rattle/blob/7669903935d06c270d47af7b71c22b1f6ef10809/universal/evidence/reference-listing-51814020259/restored-inputs/README.md) supplies the real **190-crate verified-program closure**, not the separate 79-crate reference-listing closure. The original five-member receipt's byte length (179,961), SHA-256 and ZIP CRCs were verified before reading. Its exact source revision is `3237c1496bb7566637d2bacf51c67d8c984d4e56`.

[cache-candidates.tsv](cache-candidates.tsv) lists the 190 crates in upstream order, with the correct target name and the possible cache directory suffixes. **7** library crates have no separate typing probe in [the upstream enumerator](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap/recheck/caches.sh); **183** other crates have four possible probes each: **753 candidate directory paths** in total, excluding the leading logic directory and glob. **104** labels explicitly name a target with a colon: use the package directory on the left and target name on the right, not the last package name. The last probe is `compiler/cli/verified/verified.verdict.cache`.

These are **not 753 missing or required cache directories**. The script emits a crate path only if that directory exists on the actual build. The table alone cannot establish completeness, substitute for declared actions, or tell which paths were selected. The two leading logic expressions, including the `compiler/*logic` glob, also need resolution on actual build outputs.

### Reproduce

From this directory, with Python 3:

```sh
python3 proof_cache_inventory.py ../restored-inputs/original-restored-inputs-51851501386.zip > inventory.json
sha256sum inventory.json
```

Expected JSON: 78,542 bytes, SHA-256 `9f0d529ef77c176ed7c427803aca07c587fc6b97520de59cf59e05debc8baf6b`. An independent Bash comparison against the pinned selector's path and step expansion matched all 753 candidate names in order. The SHA-256 of that sequence (one path per line, LF including the last) is `5db93a74458f830c9de33552d6807231455a76dad5f9d24b3f1efcb868ed12f7`. Truncated, same-length modified and extended receipts were all rejected. The generator also checks name uniqueness, that every declared dependency precedes its consumer, and the terminal program label. No compiler or generated code ran.

## Handoff for an actual proof run

1. Acquire a reproducible completed reference listing for that source and the independent exact MIR for `compiler/cli/verified`. The [full-listing receipt](https://github.com/SmitVadodariya/rattle/blob/83f73ac42074bc5bc4d78d13bc25a30cf9fb74f2/universal/evidence/reference-listing-51814020259/README.md) records an exit-124 deadline, not an OOM or a completed listing.
2. Obtain the genuine checked-target build products, matching tools and actual Bazel action graph. On that build, retain the unmodified output of `bootstrap/recheck/caches.sh compiler/cli/verified`, exit status and working directory. Record each listed directory's complete original contents and actual dependency/action metadata; don't synthesize directories from the TSV, sort away order, or omit instances on filename similarity. A file hash or cache count is not a substitute for the original proof material.
3. Use a suitable zero-cost environment and the unchanged [whole-program acceptance contract](https://github.com/SmitVadodariya/rattle/blob/3237c1496bb7566637d2bacf51c67d8c984d4e56/rattle/bootstrap/recheck/README.md). Upstream reports about 41 GB for the two-kernel check; this is not our measured minimum. Neither enough RAM alone nor a green bounded fixture supplies steps 1–2. Record both kernel results and exact claim/MIR comparisons before changing the gate status.
4. Per the [verified overnight plan](https://github.com/SmitVadodariya/rattle/blob/7a530bc443b57ba8f8793d80cf4957c9609db5c8/universal/RESEARCH-STATUS-20261226.md), preserve independent baselines; don't repeat the rejected earlier-stage checkpoint or alter its comparator. This inventory is independent of that experiment.
