# SPDX-License-Identifier: Apache-2.0
"""Use original pinned semantic and session tests with only a private constructor swap."""
from pathlib import Path
import hashlib,subprocess,sys

tree=Path(sys.argv[1]).resolve()
src=tree/"antt/kernels/judge/src"
tests=src.parent/"tests"
pin={
    "rules_typed.rs": "4e01a3cb4d3a3a67b5462cf2bf3d5f3c1ade28d7",
    "runs.rs": "8cbe46e9313a90ab62abba0f35c7e52be355caf6",
    "sessions.rs": "d7ac54c9237c4730c47883eb805f5d29a202ca90",
    "cheap.rs": "7a373786c0dff12c56e7937c54d36d329da9c52e",
    "common/mod.rs": "9de72c33eef24f5b72e94c743d87a835f1f6144a",
    "rules.core.antt": "4948ea972dd11ab531c9d64439e1b1fb6e09067a",
    "sessions.txt": "7317e133ab096b60ebb809e02a3972b2deb09fd2",
    "long_runs.core.antt": "3616580c67abfd835f1c0ffc137eadee1e7f411f",
    "natives.core.antt": "5b2d638558c7d7fdcd3c74fe138b769f935d6de2"
}
def pinned(path):
    data=subprocess.check_output(["git","-C",str(tree),"show","HEAD:antt/kernels/judge/tests/"+path])
    sha=hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()
    assert sha==pin[path],(path,sha,pin[path])
    return data

for source in ("sessions.txt","rules.core.antt","long_runs.core.antt","natives.core.antt"):
    # Keep the precise pinned newline bytes even under Windows checkout normalization.
    (tests/source).write_bytes(pinned(source))

swap="use antt_judge::Kernel;"
def swap_open(name,fixture):
    s=pinned(name).decode()
    assert s.count(swap)==1,(name,"unexpected original import")
    (tests/name).write_bytes(s.replace(swap,f"use crate::door::{fixture} as Kernel;").encode())
swap_open("common/mod.rs","WindowsExtendedFixtureKernel")
common=tests/"common/mod.rs"
body=common.read_bytes().decode()
point="        answer[0]\n    };"
assert body.count(point)==1
receipt="""        if answer[0]==3 && std::env::var_os("RATTLE_WINDOWS_REPORT_RESO_LIMIT").is_some() {
            let kind=answer[1];
            if kind==7 {println!("native_real_limit kind={kind} frame_bytes={} steps={steps} bytes={bytes}",frame.len());}
        }
        answer[0]
    };"""
common.write_bytes(body.replace(point,receipt).encode())
swap_open("sessions.rs","WindowsExtendedFixtureKernel")
swap_open("cheap.rs","WindowsSequentialFixtureKernel")

for test in ("rules_typed.rs","runs.rs"):
    s=pinned(test).decode()
    assert s.count("mod common;")==1
    (tests/test).write_bytes(s.replace("mod common;",'#[path="common/mod.rs"] mod common;').encode())

extra = """
#[cfg(test)]
struct WindowsExtendedFixtureKernel(Kernel);
#[cfg(test)]
impl WindowsExtendedFixtureKernel {
    fn open() -> Self {
        if std::env::var_os("RATTLE_WINDOWS_SEMANTIC_PROFILE").is_some() {
            Self(Kernel::open_windows_semantic_fixture())
        } else {
            Self(Kernel::open_windows_full_protocol_fixture())
        }
    }
    fn connect(&self) -> Door {self.0.connect()}
}
#[cfg(test)]
struct WindowsSequentialFixtureKernel(Kernel);
#[cfg(test)]
impl WindowsSequentialFixtureKernel {
    fn open() -> Self {Self(Kernel::open_windows_fixture())}
    fn connect(&self) -> Door {self.0.connect()}
}
"""
with (src/"door.rs").open("a",encoding="utf-8") as f:
    f.write(extra)
    for test in ("rules_typed","runs","sessions","cheap"):
        f.write(f'\n#[cfg(test)]\n#[path="../tests/{test}.rs"]\nmod windows_extended_{test};\n')
