# Windows process lifecycle contract probe
Standalone test executable. It neither builds nor enables the Windows CLI,
changes the existing `antt-process-sys` process API, modifies a trusted block,
nor changes protections. The only process terminated is its own explicitly
spawned disposable child. No privilege is requested.

- Open an owned ready child for SYNCHRONIZE only, observe an unsignaled live
  process, release it via a single byte, observe a signaled retained object,
  and report what a fresh PID lookup says after dropping all owned handles.
- Never interpret access denied, ambiguous OS lookup, invalid PID input or an
  arbitrary retained object's exit as permission to delete a real cache entry.
  A real absent/stale-owner classifier must address PID reuse and cache creation
  identity. The explicit error-code-5 control is synthetic and labeled as such.
- Use a CRT exit as a positive control for a real atexit callback, compare it
  to a child calling `TerminateProcess(GetCurrentProcess(), ...)`, and verify
  exact status and output. A deliberately non-memory CRT exit with status 3
  shows why status 3 by itself cannot establish allocation refusal.

Remaining Windows CLI contracts: reliable allocation-refusal reporting
without mislabeling a native abort; conservative foreground/progress ownership;
the cache lease identity rule; and separate proved-store memory mapping in
`antt-core`. This probe does not close any of them or establish policy parity.

References: [OpenProcess](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-openprocess),
[TerminateProcess](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-terminateprocess),
[CRT exit](https://learn.microsoft.com/en-us/cpp/c-runtime-library/reference/exit-exit-exit).
