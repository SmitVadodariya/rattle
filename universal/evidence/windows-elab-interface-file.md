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

## Standalone acceptance
[Run 50861157694](https://github.com/SmitVadodariya/rattle/actions/runs/50861157694) on
`b57fc9f29c548aac84b47c4397e7a9307cb058c6`: native Windows Server 2025 x64/MSVC
and Ubuntu 24.04 both passed **2/2** optimized tests. The fixture recorded 131,072
input bytes, 2,048 explicit offsets, and all 75,776 result bytes from eight
threads. Both platforms compared bytes exactly. The additional control retained
a real cursor at 5 across a successful offset-2 read and EOF at offset 7.
Actual crate diagnostics are in [the independent integration run](https://github.com/SmitVadodariya/rattle/actions/runs/50861615228).
