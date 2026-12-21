# Positioned reads: Windows interface archive slice
Base `0e1d0e5ba687028144c6453a631bb1239540b8e0` already integrates the verified meter and AppendVec component
changes (no native CLI release). In the [original full build](https://github.com/SmitVadodariya/rattle/actions/runs/50859906479)
the `antt-elab` interface reader attempts Unix-only positional I/O and the
lower-step folder identity check uses Unix-only dev/inode metadata.

This patch moves the interface reader to an owned adapter. Unix still uses
the existing `pread`-style Rust method. Windows performs seek/read/restore
under a private per-file mutex. Rust's Windows `FileExt::seek_read` changes the
file position, so using it without ownership and synchronization is not the
same as Unix `read_exact_at`. No extra dependencies or unsafe code. No weaker
archive checks, lazy reads, offset/EOF semantics, or original file identity
claims are substituted. The exact source adapter is independently compiled
with warnings denied and tested on native Windows/MSVC and Ubuntu. Full
`antt-elab` still needs a reviewed stable handle-identity solution; this
workflow does not claim the blocked consumer builds.

[Windows FileExt semantics](https://doc.rust-lang.org/std/os/windows/fs/trait.FileExt.html)
