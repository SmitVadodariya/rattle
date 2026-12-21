# Structured scheduler admission diagnostics

These four original ZIPs preserve the exact input records and commands, seven per-case status-2 outcomes with empty stdout, and the actual AnTT checker diagnostic. Nothing executed before the wrapper was admitted.

- [50863520595](https://github.com/SmitVadodariya/rattle/actions/runs/50863520595), source `5083806380bc6704a7af697ac43b82e0ad201988`: AnTT interpreted `yes` as the native decision constructor, not a fresh case binder. Artifact 17463544006 (ARM64) and 17465390693 (x86-64).
- [50863766492](https://github.com/SmitVadodariya/rattle/actions/runs/50863766492), source `b6bfcf0fd32fb0f588abadcbcd0914572cd0856f`: AnTT required explicitly bound variants rather than reusing the unmatched scrutinee in the catch-all. Artifact 17464938088 (ARM64) and 17463014973 (x86-64).

The corrected successful scheduler is in the parent archive; the failure artifacts are not regenerated or normalized.
