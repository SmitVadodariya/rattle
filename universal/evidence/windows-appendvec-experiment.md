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
