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
