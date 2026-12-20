# Stage 1 status at 22:51 IST on 19 December 2026

**Closed on 20 December.** [Backend job 155853258247](https://github.com/SmitVadodariya/rattle/actions/runs/50493443067/job/155853258247) finished successfully at 23:09 IST on 19 December. The command exited 0, the isolated no-argument check returned its expected 1, and the [079 verifier](../standalone/check_bootstrap.py) matched the binary saved downstream to the logged digest. The following snapshot preserves the earlier observation.

[Run 50493443067, attempt 1](https://github.com/SmitVadodariya/rattle/actions/runs/50493443067) · [Workflow](https://github.com/SmitVadodariya/rattle/blob/ca9897e41fdbb441f3f96b2045efa68bfe270852/.github/workflows/universal-stage-one-checkpoint.yml) · [Checkpoint driver](https://github.com/SmitVadodariya/rattle/blob/ca9897e41fdbb441f3f96b2045efa68bfe270852/universal/tools/stage-one-checkpoint.sh) · [Assembly script](https://github.com/SmitVadodariya/rattle/blob/ca9897e41fdbb441f3f96b2045efa68bfe270852/rattle/bootstrap/assemble.sh)

This is a read-only observation of the separate trial at `ca9897e41fdbb441f3f96b2045efa68bfe270852`. All times below are IST. See the linked run for later changes.

## Why it takes hours

The [earlier run](https://github.com/SmitVadodariya/rattle/actions/runs/50461026539) reached a 330-minute limit without a verified compiler. The retry gives the frontend and backend separate runner jobs. Each job allows 360 minutes, including setup. The compilation command within each job has a 310-minute limit. Those limits are ceilings, not completion estimates. The driver sets two workers and keeps the original batch sizes. Each runner builds AnTT and generates sources using its own cache directory.

The [frontend job](https://github.com/SmitVadodariya/rattle/actions/runs/50493443067/job/155800951427) ran from 19:01:43 to 21:51:14, a duration of 2 h 49 min 31 s. The final AnTT summary reported 1,712 imported modules elaborated and no cache hits for that check. Its command returned 0. The progress samples count compiler intermediate representation (MIR) files, which vary in work per file.

| Time | Named crates | MIR files |
| --- | ---: | ---: |
| 19:53:59 | 76 | 0 |
| 19:56:59 | 76 | 223 |
| 20:29:59 | 76 | 1,453 |
| 20:59:59 | 76 | 1,999 |
| 21:29:59 | 76 | 2,519 |
| 21:47:59 | 76 | 2,664 |
| 21:50:59 | 76 | 2,679 |

## Handoff and outstanding checks

The frontend sealed 6,765 members totaling 1,041,248,853 uncompressed bytes. The [uploaded artifact](https://github.com/SmitVadodariya/rattle/actions/runs/50493443067/artifacts/17318199044) is 131,604,694 bytes. GitHub's artifact ID, run revision and size agree with the run and upload records. The upload log and artifact metadata both report SHA-256 `ae85961d566d64e484c86746311f68e20da5236dcf1a79e1870556db05b9d207` for the outer ZIP. This comparison did not redownload or independently validate its contents.

The [backend job](https://github.com/SmitVadodariya/rattle/actions/runs/50493443067/job/155853258247) started at 21:51:16. Same-run artifact identity, download and isolated test setup passed. At 21:51:56 the combined checkpoint verification, assembly and final checks step began. It was still in progress at the snapshot. The script restores the intermediate files, computes backend hints, checks Target.antt and Compiled.antt, creates the executable and checks its isolated no-argument CLI behavior. The MIR count can stay at 2,679 throughout backend work.

The job log download was unavailable and the public page required sign-in for live output. No individual backend substep, progress percentage, stall or finish time can be established from the step label. Before crediting Stage 1, check the backend exit, executable digest and isolated smoke result. Later stages, fixed-point checks and the original scalar fixture still need their own evidence. No running job or workflow was changed.
