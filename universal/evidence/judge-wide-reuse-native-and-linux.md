# Judge exact same-owner wide-object reuse

All jobs in [run 50738962948](https://github.com/SmitVadodariya/rattle/actions/runs/50738962948) passed at [experimental source cc44f790](https://github.com/SmitVadodariya/rattle/commit/cc44f79023617775f1f718a9703965a471310428). The full trusted Windows Judge is still unavailable. This stage adds reuse of live canonical Big objects to the optional native wide arena; it is not general Windows term interning, native proof, or a change to `main`.

## Selected actual lookup semantics

The real Linux [`Machine::is`](https://github.com/SmitVadodariya/rattle/blob/cc44f79023617775f1f718a9703965a471310428/antt/kernels/judge/src/machine.rs) keeps its existing first/near/hot/far lookup policy. It now uses the shared existing row-hint comparison, verifies the stored header exactly, and compares the exact length and each limb/part through a bounded payload view. The wide hash fold is the existing algorithm expressed over Cell or scalar input, not a new hash. The native Big-only candidate uses its own bounded buckets (not the full Machine tables). A bucket hit is a hint, not authorization: verify private owner/generation and row offset first, then exact native stored header, native readable extent and every limb. A duplicate returns a handle to the **same private identity**, not a newly published object. An invalid or inaccessible candidate refuses the request instead of falling back to a new object.

## Measured results

| Gate | Observed outcome |
| --- | --- |
| [Windows Server 2025 x64 MSVC VM](https://github.com/SmitVadodariya/rattle/actions/runs/50738962948/job/156569501707) | Normal duplicate and equivalent input with trailing zero limbs reused the same lease with **no cursor, committed-frontier, or index growth**. Recovered **37,833 original door-test source bytes / 4,730 limbs**, SHA-256 `d4d568877124f6e6d2d636db294ca69f8df6476f7185719843c49fb0aee6a48c`. **129** real source prefixes matched the old wide fold exactly. |
| Native negative index controls | A deliberately offered matching hint and equal header with a distinct real payload did not match; no collision search. Wrong row offset was refused. A different owner at the same numeric index and a stale generation after index reuse both refused with inaccessible headers before memory access. A real decommitted interior page refused a matching live duplicate and did **not** grow storage or append another object. After exclusive recovery it returned the same identity. Both native reservations became FREE. |
| [Original Linux Judge release suites](https://github.com/SmitVadodariya/rattle/actions/runs/50738962948/job/156569501355) | **88 passed, 0 failed, 0 ignored**, without full compiler-proof inputs. |
| [Independent Linux baseline vs. candidate wire](https://github.com/SmitVadodariya/rattle/actions/runs/50738962948/job/156569501691) | Two accepted and two typed rejection transcripts were byte-identical including cost fields, SHA-256 `48f76a65e40c3d60e360d906d6504469b2406e49c93cddc398ee5dabb0431fcd`. The existing injected pending-reply retraction/close behavior and separate healthy reuse controls passed. |

- [linux-wide-reuse-byte-parity-receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50738962948/artifacts/17412110862) (1492 bytes, `sha256:8436341509596e78f4beed075638391eaf02d19249ff40ee43043c43eec3ed22`).
- [linux-wide-reuse-regressions-receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50738962948/artifacts/17411717396) (2655 bytes, `sha256:c6c7c217c6966a509221e48f148ea419a5bff8a5803a2711c8191b1564bf5f44`).
- [windows-exact-wide-reuse-receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50738962948/artifacts/17411372138) (569 bytes, `sha256:bac8e95d72dfd9e090f58175612704277e1422044b96f7790ec89db7b8fc5560`).

**Next precise boundary:** the native candidate buckets are not the actual shared near/hot/far table lifecycle and the optional native store is not plugged into the real Judge. Integration needs ownership/lifetime-aware routing of real table rows to published capabilities (not raw Machine addresses) and separately validated reset/reclaim, including an original `Machine::is` header access that currently assumes a fully mapped `Room`. Keep Session startup refused and preserve accepted Linux reply/error semantics until those invariants are verified.
