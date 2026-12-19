#!/usr/bin/env python3
"""Generate a bounded stdout witness from the already validated core-only probe."""
import hashlib
import sys
from pathlib import Path

CORE_PROBE_SHA256 = "04c491466f764d966ff07f31cd5f47ccfa0c309fef9d98243945088595d801ae"
ORACLE_SHA256 = "9c0502312a633b6ea83298b8ae6c758a53929b46e190875bc587f10abbdae1da"
# The pinned frontend reserves system_call for library crates. Use a minimal
# test-only os crate; never change the compiler, core, or original 040 fixture.
OS_SHIM = r"""#[system_call = "write"]
pub unsafe fn write(number: u32, bytes: *const u8, size: usize) -> isize;
"""
STDOUT_IO = r"""#[unconfined]
fn emit_decimal(mut value: u32) -> bool {
    let mut digits = [0u8; 11];
    digits[10] = 10u8;
    let mut start = 10usize;
    loop {
        start = start - 1;
        digits[start] = ((value % 10u32) as u8) + 48u8;
        value = value / 10u32;
        if value == 0u32 { break; }
    }
    while start < 11usize {
        // Copy one byte to a local, whose address remains valid for this call.
        let digit = digits[start];
        let count = unsafe { os::write(1u32, &raw const digit, 1usize) };
        if count != 1isize { return false; }
        start = start + 1usize;
    }
    true
}

"""

def make(root):
    if hashlib.sha256((root/"expected.txt").read_bytes()).hexdigest()!=ORACLE_SHA256:
        raise ValueError("pinned 040 decimal oracle changed")
    s=(root/"reference/src/main.rt").read_bytes()
    if hashlib.sha256(s).hexdigest()!=CORE_PROBE_SHA256:
        raise ValueError("core-only precursor source changed")
    source=s.decode("utf-8")
    for label in (2,3):
        part=f"if x != alternative(a, {'b' if label==2 else 'seed'}) {{ return {label}; }}"
        if source.count(part)!=1:
            raise ValueError("unexpected validated probe")
        source=source.replace(part,part+"\n        if !emit_decimal(x) { return 6; }")
    marker="fn main() -> u8 {"
    if source.count(marker) != 1:
        raise ValueError("unexpected witness entry point")
    source=source.replace(marker,STDOUT_IO+marker)
    dest=root/"stdout/src/main.rt"
    shim=root/"stdout-os/src/lib.rt"
    dest.parent.mkdir(parents=True)
    shim.parent.mkdir(parents=True)
    dest.write_bytes(source.encode("utf-8"))
    shim.write_bytes(OS_SHIM.encode("utf-8"))
    print("Reduced stdout source sha256:",hashlib.sha256(dest.read_bytes()).hexdigest())
    print("Test-only os shim sha256:",hashlib.sha256(shim.read_bytes()).hexdigest())

if __name__=="__main__":
    make(Path(sys.argv[1]))
