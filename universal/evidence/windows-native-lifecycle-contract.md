# Actual Windows process lifecycle observations
Native Windows Server 2025 x64/MSVC [run 50867192680](https://github.com/SmitVadodariya/rattle/actions/runs/50867192680/job/157004263288)
passed two parent tests on `f1719863b717879e637446d83afce5bf3c038468`.
One helper is deliberately excluded from the parent runner and invoked in its
disposable child instances. The process observed live, then still appeared
as an exited object even in fresh PID lookup after the test dropped its
owned handles. This is one operating-system observation, not proof of the
absence of PID reuse. The unknown-code-5 control was defined in the test, not
an OS access-denial observation. None authorizes stale-cache deletion.

The intentional non-memory CRT exit returned **3** and wrote the CRT atexit
marker. The self-only immediate exit returned **37** and wrote neither
cleanup marker. Thus status alone is not OOM classification; reuse existing
conservative lifecycle semantics and verify a real allocation-refusal
contract before wiring CLI consumers. No process unrelated to this test was
opened for termination; no default code or trusted kernel changed.

[Original artifact 17465438119](https://github.com/SmitVadodariya/rattle/actions/runs/50867192680/artifacts/17465438119),
5,817 bytes SHA-256 `18b3cacbb0adebc6a6dc069b994490a3b9d91af232ca8c23f5b4050fdbb4dd58`.
