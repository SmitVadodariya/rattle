# Recovering a lost MIR translation on the three-crate checkpoint

**Pass for this checkpoint only.** [GitHub run 51858186884](https://github.com/SmitVadodariya/rattle/actions/runs/51858186884/job/160326695626) restored the complete measured `core/os/access` + fixture working directory onto a fresh runner. One real raw/derived module pair, selected from 506 ordinary candidates, was removed from a private copy. With the same source, dependency manifest and flags, the original stage0 regenerated both files.

| Original file | Bytes | SHA-256, before and after |
|---|---:|---|
| `Mir3338` | 66,099 | `c71223df81be74ac6e3234062203308da04d9f343d846a50c1f201040083ba56` |
| `src/Mir3338.antt` | 67,049 | `5961d81cc248a5eb606d4120f43100e810fb7ec91dbfc12cfcca22e482757a09` |

The CI comparator matched all 2,409 semantic paths with no additions or omissions. An independent comparison of the original and resumed manifests found all 3,056 paths present on both sides; only three log file records differed: `Mir3338.log`, `Syntax100_access.log`, and `Syntax100_core.log`. A claim that the entire directory was byte-identical would be incorrect.

Exit 0 in 130.81 seconds (measured recovery phase; no cap hit). Final pre-assembly work 436,136,695 B, cache 465,640,864 B, 548 MIR modules, four named modules. Original cold measurement: 817.03 s. This recovers one lost pair using the **whole** three-crate checkpoint; it is neither a fresh full rebuild nor a general recovery or speed guarantee.

## Reproducible evidence

- Source: `3237c1496bb7566637d2bacf51c67d8c984d4e56`. Harness: `24764428c3924563262fcbbc9a7e018182c3badc`.
- Original [three-crate evidence](../actual-three-crate-prefix/README.md). Whole-work gzip SHA-256 `48d2af940b9705a72aae684909e08e7a9fa15d7b46d84fb98b08fd987bd76cab`; original manifest `53e2d65d3ac0dcddcd5019211b4796efb0746f75b72f7324cf8677c3a03dc57b`.
- [Unmodified recovery ZIP](original-recovery-receipt.zip), [GitHub artifact 17877036205](https://github.com/SmitVadodariya/rattle/actions/runs/51858186884/artifacts/17877036205): 142,789 bytes; SHA-256 `cfbd41eac78c0e2c03f3d9e965b065347fbd6ec38fbafab78ab91d2e548648a8`; all eight ZIP members passed CRC. Includes full resumed manifest, recovery script, selected input identity, output comparator, resource samples and log.
- [Comparison](recovery-comparison.json), [lost inputs](intentional-missing.json), [resource result](termination.json), [pre-assembly boundary](resumed-boundary.json).

**Next separate question:** Can the smaller 1,299-path checkpoint alone regenerate this same 2,409-path semantic result under the same limits? Test from an empty output directory and cache using only the retained source subset, pinned original sources, stage0 and exact flags. Record missing prerequisites, not reconstructed inputs from the whole artifact. Compare against the independent cold manifest and stop before assembly. Until then, only the whole-checkpoint recovery tested here is established. No executable comparison in this run, no target execution, no 79-crate fit measurement and no full compiler proof.
