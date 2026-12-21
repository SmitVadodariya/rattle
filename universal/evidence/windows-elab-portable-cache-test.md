# Lower-cache functional test: portable harness
The original native attempt [50862439358](https://github.com/SmitVadodariya/rattle/actions/runs/50862439358)
did not run the Windows test. Cargo must compile the entire elab libtest binary
before applying the test filter. Ten Windows E0433 diagnostics came from
unguarded Unix `symlink` functions/imports in pre-existing project, cache, IDE
and module fixtures, including directory/dangling-directory and file links.

This branch changes only test fixture wiring and its CI. The same genuine links
are built with explicitly typed Win32 symlink APIs and the original Unix API.
No symlink privilege is requested or changed, no link is replaced with a fake,
and no unsupported test gets a pass. The original test assertions, production
elaborator, identity/nonidentity rule, dependency lockfile, trusted policy,
and process/CLI code are unchanged.

The full Windows CLI still has distinct process-system semantics and proved-store
memory mapping work. Neither is part of this fixture portability correction.

## Verified actual cache gate and typed fixtures
[Run 50864726456](https://github.com/SmitVadodariya/rattle/actions/runs/50864726456)
tested `e7c7d0c7fbddfd48aab574a8df193779d74e3b2b` on Windows Server 2025
x64/MSVC and Ubuntu 24.04. Each passed the **three selected cases**, not the
whole suite: the original lower cache gate, the project directory symlink,
and linked project-file fixture. The same production gate observed
`original=true absent=false replacement_same_bytes=false restored=true`
on both hosts, with no privilege settings changed. These tests did not
change the elaborator’s no-unsafe-code policy.

Original [Windows ZIP 17467265573](https://github.com/SmitVadodariya/rattle/actions/runs/50864726456/artifacts/17467265573)
SHA-256 `21f543eef673e5ec9a0a4dd0928fd6dc5d165267e66f19e2e7ff82df886df6c8`.
Original [Ubuntu ZIP 17466746391](https://github.com/SmitVadodariya/rattle/actions/runs/50864726456/artifacts/17466746391)
SHA-256 `445b0e71bf5aea5f20ff48fb87eaab331b6ad5ee38479147da720658bc307d6b`.
