# Native Windows budget discovery and fail-closed Judge startup

Both jobs in [run 50735118442](https://github.com/SmitVadodariya/rattle/actions/runs/50735118442) passed. This is an experimental branch only; main and upstream are unchanged. The tested source is commit [b2111965](https://github.com/SmitVadodariya/rattle/commit/b21119654e8e92b30c935a473712d5b8a53e1542). No full Windows judge, independent checker verdict, or proof was run.

## Actual candidate entry

`win-budget-preflight` opts in only for Windows x86-64 MSVC. The tracked `Kernel::open` invokes [the Win64 budget module](https://github.com/SmitVadodariya/rattle/blob/b21119654e8e92b30c935a473712d5b8a53e1542/antt/kernels/judge/src/windows_budget.rs), whose startup result can only describe unavailability, and returns the existing empty-kernel state before `Session::begin`. Other platforms and default builds keep their original opening path. On Windows the tested projection compiles the exact candidate opening function plus the original no-session branch, verifying it byte-for-byte against the pinned prior source. The projection cannot run the remainder of `Door::exchange`. Code that constructs a full trusted engine stays outside this test.

The module independently records **address geometry**, **current private commit**, **the available commit hint**, and any **configured immediate Job limits**. None is an enforceable reservation guarantee. In particular, no immediate Job limit means *unreported at that level*, not unlimited. There is no conversion to the Unix `address_space()` return. Win32 contract references: [Job query](https://learn.microsoft.com/en-us/windows/win32/api/jobapi2/nf-jobapi2-queryinformationjobobject), [nested effective limits](https://learn.microsoft.com/en-us/windows/win32/procthread/nested-jobs), [global/process commit observations](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/ns-sysinfoapi-memorystatusex), [page geometry](https://learn.microsoft.com/en-us/windows/win32/api/sysinfoapi/ns-sysinfoapi-system_info).

## Receipts

| Gate | Measured result |
| --- | --- |
| [Native Windows x64 hosted VM](https://github.com/SmitVadodariya/rattle/actions/runs/50735118442/job/156557583795) | Reported 4,096-byte pages and 65,536-byte allocation granularity. User VA span 140,737,488,224,256 bytes and example process private commit 659,456 bytes are different measurements, neither the usable proof budget. |
| Actual direct Job | Observed explicit 67,108,864-byte process *and* job cap after native membership verification. |
| Actual nested Jobs | Process belonged to both inner and outer Jobs. Immediate inner query reported neither cap, but the real outer cap denied the 100,663,296-byte Windows commit attempt with error 1455. A separate 1 MiB commit succeeded and was released. No inference of effective headroom was made. |
| Startup boundary | Existing unavailable-kernel response `030700000000000000` was byte-exact twice per state: inherited Job, direct capped Job, nested Job. Caller prefix was untouched and no Session was created in any state. |
| [Linux unaffected controls](https://github.com/SmitVadodariya/rattle/actions/runs/50735118442/job/156557584198) | Original accepted and TypeMismatch requests passed with feature absent and also enabled on Linux. Prior injected reset oracle passed: a seven-byte pending answer including prefix was framed but **not completed**, then retracted when the existing error closed that Door; a different Door of the same Session still accepted the next valid frame. Separately, healthy same-Door reuse passed. |

- [native-judge-budget-receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50735118442/artifacts/17410255982) (464 B, `sha256:8d163cea3d75454350fd1626c7b738fccedd4d4bb83edde62733206a7ceb9eb3`).
- [unchanged-linux-protocol-receipt](https://github.com/SmitVadodariya/rattle/actions/runs/50735118442/artifacts/17410106929) (1502 B, `sha256:bef689e7084721966adcc7bfceb2af4c4c3fad2fc602d58baafc60833b617a58`).

## Next acceptance boundary

The native budget observer does not change any proof or wire protocol and does not make the full Windows crate build. A separately reviewed target memory backend needs a checked accessible span **before** creating a complete borrowed Judge window, stable-address growth, and correct owner/accounting and cleanup semantics. Neither a current commit hint nor the range of legal user addresses suffices to back references. Preserve the original pending-reply failure and completed-frame behavior independently; do not rely on the narrower Linux probe as a native Judge pass.
