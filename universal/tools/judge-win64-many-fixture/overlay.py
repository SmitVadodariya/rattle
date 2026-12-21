# SPDX-License-Identifier: Apache-2.0
"""Run the original 200-session fixture on the actual native test-only constructor."""
from pathlib import Path
import hashlib,subprocess,sys
tree=Path(sys.argv[1]).resolve()
judge=tree/"antt/kernels/judge"
raw=subprocess.check_output(["git","-C",str(tree),"show","HEAD:antt/kernels/judge/tests/cheap.rs"])
assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()=="7a373786c0dff12c56e7937c54d36d329da9c52e"
s=raw.decode()
imp="use antt_judge::Kernel;"
end="""        assert_eq!(answer[0], 0);
    }
}"""
assert s.count(imp)==1 and s.count(end)==1
s=s.replace(imp,"use super::NativeManyFixtureKernel as Kernel;")
s=s.replace(end,"""        assert_eq!(answer[0], 0);
    }
    let live=crate::raw::fixture_backed_bytes();
    assert_eq!(open.len(),200);
    assert!(live>=200*(16<<20) && live<5<<30);
    drop(open);
    let final_charge=crate::raw::fixture_backed_bytes();
    assert_eq!(final_charge,0);
    println!("actual_native_sessions=200 accepted_original_frames=200 raw_backing_while_all_live={live} retained_raw_backing={final_charge}");
}""")
(judge/"src/windows_many_sessions_fixture.rs").write_text(s,encoding="utf-8")
with (judge/"src/door.rs").open("a",encoding="utf-8") as f:
    f.write("""
#[cfg(test)]
struct NativeManyFixtureKernel(Kernel);
#[cfg(test)]
impl NativeManyFixtureKernel {
    fn open() -> Self {
        // One explicit, disposable test process. Default public startup never
        // runs this; reserve is still accounted and every Win32 allocation checked.
        crate::raw::fixture_multi_session_profile();
        Self(Kernel::open_windows_fixture())
    }
    fn connect(&self) -> Door {self.0.connect()}
}
#[cfg(test)]
#[path="windows_many_sessions_fixture.rs"]
mod windows_many_sessions_fixture;
""")
