# Exact combined-candidate native verification

Tested commit: `2cc62e4c6173dd9abad70bbe476d6b3f50c0515a`. [Run 51808784631](https://github.com/SmitVadodariya/rattle/actions/runs/51808784631), Windows job 160168706311, Linux job 160168706540, both completed successfully. The 768 MiB Windows profile, original upstream classical-axiom allowances for the wide logic checks and two explicitly smaller core diagnostic arenas are unchanged; this does not certify 256 MiB or the full compiler theorem.

| Gate | Observed |
|---|---|
| Windows | Four native MSVC executables; 97 crate tests; 5 process-sys tests (1 upstream ignore); translator 174; standalone core 38; proved 19; Judge 84 ordinary + five separately named native witnesses = 89, all passed. |
| Windows logic | 22/22 top-level logic projects and cubical exit 0; 3,538 .oantt files and no cache identity warning; both kernels passed base library and combined wide checks; classical axioms explicitly allowed. |
| Linux | Translator 174 unit + 2 integration = 176, Judge runs 32, core integration 39; all passed. |
| Boundary | Mixed-tree functional gate passed; dependency notice in antt/Cargo.toml lines 9–11 still outstanding. No main merge or upstream submission. |

The original ZIP is exactly the GitHub artifact (ID 17859811966), 291,606 bytes, 15 entries with valid CRCs; SHA-256 matches provider metadata. Linux log is the connector's complete decoded UTF-8 log text (50,663 bytes), with job checkout SHA, commands, outputs and five successful test-results lines. GitHub masks the token in its own public log; no secret pattern detected. Retained as evidence, not instructions.

`SHA256SUMS` binds the actual raw Windows ZIP and decoded Linux log. This archival branch adds evidence only after the pinned code was tested; it does not rerun CI or change the tested candidate.
