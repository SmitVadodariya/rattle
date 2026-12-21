# Native semantic evaluation: failures before any printed result

These are four original GitHub Actions ZIPs. They preserve the prescribed inputs and oracle, generated driver including the untouched MIR, actual native command and host, separated stdout/stderr and exact failure statuses. Neither attempt produced a printed semantic observation. They are **not** successful executions of the complete seven-case evaluation.

| Attempt | Native run | Exact source commit | What actually happened |
| --- | --- | --- | --- |
| Export | [50860597253](https://github.com/SmitVadodariya/rattle/actions/runs/50860597253) | `6b9bc00e8112a6c468236f0d41b9b36ff22ec38b` | Status 2; 21 declarations admitted, one rejected. AnTT refused to export an unfolding result that disclosed private `Observation` and `Tally` names. |
| Combined evaluation | [50860803331](https://github.com/SmitVadodariya/rattle/actions/runs/50860803331) | `ab98c35d256ce458aad599064584dd81c76f717c` | Status 3; all 22 declarations admitted, no holes. Computing the combined value stopped at AnTT's default 50,000,000-step limit on both hosts. |
| Per-case continuation | [50861172929](https://github.com/SmitVadodariya/rattle/actions/runs/50861172929) | `37cf4ba73995711705e873cb3c281a0349fb053c` | In progress at this checkpoint, with separate observations and a bounded 240M steps / 150 s per case. |

Untouched Actions artifact IDs, in archive filename order: export-aarch64 17464045671, export-x86_64 17463816070, step_limit-aarch64 17464205553, step_limit-x86_64 17463771436. Run `python3 check.py` from this directory to verify bytes and observed failure boundaries without rerunning anything.

The earlier accepted native frontend/typechecker checkpoints stand unchanged. This investigation never runs a complete compiler proof or generated machine-code program.
