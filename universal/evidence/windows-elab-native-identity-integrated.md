# Integrated Windows elaborator directory identity (experimental)
The observable directory identity contract passed on actual native Windows
in [50861518145](https://github.com/SmitVadodariya/rattle/actions/runs/50861518145).
At [50861615228](https://github.com/SmitVadodariya/rattle/actions/runs/50861615228),
the exact positioned reader removed eight elab compiler diagnostics, leaving
only the Unix-only directory metadata import and dev/inode methods; Linux
passed the full crate check.

This variant uses a narrow, safe public metadata API at the already permitted
`antt-process-sys` unsafe-code boundary. The file-only feature neither exports
nor uses any process lifecycle implementation. Existing default callers still
build the original POSIX process code; that remains a Windows consumer build
blocker. We add no third-party dependency, do not change any toolchain or
proof crate, and keep the elaborator's `#![forbid(unsafe_code)]`. On Windows
both handles must be readable for attributes and agree on their OS volume ID
and full 128-bit file ID. Errors and unsupported file IDs refuse. On Unix,
device/inode comparison is unchanged. No CLI or trusted release is inferred
from a scoped library build.

This branch updates the AnTT-workspace lockfile only for the added internal
dependency edge. Do not integrate into upstream or the default Rattle
workspace until its separately owned dependency/lockfile and release checks
are reviewed. The separate `antt-core` Windows mapping link issue persists.

## Native crate-check acceptance
[Actual run 50862200384](https://github.com/SmitVadodariya/rattle/actions/runs/50862200384)
checked `8d68181c57e1325dc9c42a2acc10d664fb4fa1b8` with
`cargo check --locked -p antt-elab` on native Windows Server 2025 x64/MSVC and
Ubuntu 24.04, both successful. The exact integrated Windows file-boundary
helper then passed its live directory replaced-at-same-path test. Its native
receipt refused missing and regular-file paths and reported a different
full 128-bit identity for the replacement while the original handle stayed open.

Original artifacts: [Windows 17464117477](https://github.com/SmitVadodariya/rattle/actions/runs/50862200384/artifacts/17464117477)
and [Ubuntu 17464288325](https://github.com/SmitVadodariya/rattle/actions/runs/50862200384/artifacts/17464288325).
For the later extra test driving the actual cache's `Lower::folders_have_stayed`
rather than just its helper, see [run 50862439358](https://github.com/SmitVadodariya/rattle/actions/runs/50862439358).
Scope: verified library check + native metadata helper, not a native CLI build,
trusted Judge, release, or compiler proof.
