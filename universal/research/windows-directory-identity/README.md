# Held directory identity: independent Windows contract test
This is a standalone experiment with a disposable directory tree. It does
not put unsafe code in the elaborator, change a trusted kernel, or certify a
native CLI.

Tests hold the original directory open, rename it, create a different
directory at its former path, compare the actual handle identities, and
restore the original. An absent path and a regular file must refuse, not
pass the identity check. Unix compares device/inode as before. Native
Windows uses the volume serial plus the full 128-bit file identifier from
FileIdInfo, with a handle opened for attributes only. No privilege is
requested. Separate opens are required to prove the *pathname's current*
object, not just that a held handle still describes the original object.

Candidate integration needs an approved narrow filesystem boundary or
existing validated stable safe dependency. Leave the elaborator's
`#![forbid(unsafe_code)]` and published acceptance policy unchanged.
A handle query failure or unsupported filesystem stays unknown/refused;
timestamps and path normalization are not identity substitutes.

Microsoft: [native file identity](https://learn.microsoft.com/en-us/windows/win32/api/winbase/ns-winbase-file_id_info).
