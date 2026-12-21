# Native Windows AppendVec reservation experiment
This narrow experimental branch starts at clean candidate `755c69f22d32bf734fa75b26e0af5a4d27de0871`. It does
not alter the Judge, its release gate, native CLI admission, LLVM targets, or
the kernel's global allocation caps. It uses native Windows reserve/no-access
and adjacent commit, never changes already published pages, and releases the
whole reservation once after the last owner. An unsuccessful commit never
advances the writable frontier. No executable mappings or separate runtime are
introduced. Windows has no POSIX RLIMIT_AS field; Job commit restrictions are
not interpreted as an address-space limit. Every actual reserve/commit still
goes through Win32.

The isolated release tests run on Windows Server 2025 MSVC and Ubuntu 24.04.
The native test observes two readable-writable committed spans via
`VirtualQuery`, proves the second really stayed reserved/no-access until
requested, checks an exact retained byte and a freshly committed zero byte,
and confirms whole-reservation release. It keeps the existing AppendVec
publisher/readers suite and cross-chunk test. Tests run serially to isolate
the owned allocation. Artifacts preserve sources, command, toolchain and logs
for passes and failures. A full native CLI build remains a separate gate.

[VirtualAlloc](https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-virtualalloc) ·
[VirtualFree](https://learn.microsoft.com/en-us/windows/win32/api/memoryapi/nf-memoryapi-virtualfree)

## Native acceptance
[Run 50859602545](https://github.com/SmitVadodariya/rattle/actions/runs/50859602545)
tested `1efcc32f61f66f56edc3d44a08578dea56281483` on Windows Server 2025
x64/MSVC: **18/18** unit tests, **2/2** doctests. Ubuntu 24.04:
**17/17** unit tests, **2/2** doctests. Exact original native observation:
67,117,056 bytes reserved, 4,096-byte pages, both ranges started MEM_RESERVE.
First range committed while the second stayed reserved. The second committed
only when requested. Prior byte was still 0xA5, the newly committed byte was 0,
and the final OS state after dropping the owner was MEM_FREE.
