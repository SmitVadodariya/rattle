// SPDX-License-Identifier: Apache-2.0
//! Compiles against the ordinary, non-cfg(test) library; only public API is visible.
#![cfg(all(target_os="windows",target_arch="x86_64",target_env="msvc"))]

#[test]
fn linked_ordinary_windows_library_never_admits_trusted_requests() {
    use antt_judge::Kernel;
    const WELL_FORMED: [u8;15]=[99,0x80,0x80,0x40,5,1,4,0,0,0,0,0,1,0,0];
    const UNAVAILABLE: &[u8]=&[3,7,0,0,0,0,0,0,0];
    let k=Kernel::open();
    for d in [k.connect(),k.connect()] {
        let mut d=d;
        for _ in 0..3 {
            let mut answer=vec![91,92];
            assert!(d.exchange(&WELL_FORMED,0,&mut answer));
            assert_eq!(&answer[..2],&[91,92]);
            assert_eq!(&answer[2..],UNAVAILABLE);
        }
    }
    println!("linked_native_public_default_refuses=true feature_budget={} checked_same_unavailable_reply=6",cfg!(feature="win-budget-preflight"));
}
