// SPDX-License-Identifier: Apache-2.0
// Direct public wire replay using the EMPTY and false declaration examples
// from antt/kernels/proved/tests/sessions.rs. No trusted declaration is sent.
#![forbid(unsafe_code)]
const LIMITS: &[u8] = &[0xff,0xff,0x7f,0xff,0xff,0xff,0x7f];
const EMPTY: &[u8] = &[2,0,0,0,0,0,0,1,0,0];
const WRONG: &[u8] = &[1,3,1,11,0,0,0,0,0,0,0,0];

fn run() {
    for pass in 0..3 {
        let fast = antt_judge::Kernel::open();
        let proved = antt_proved::Kernel::open();
        for (kind,frame,expected) in [
            ("empty-type",[LIMITS,EMPTY].concat(),Some(0u8)),
            ("wrong-body",[LIMITS,WRONG].concat(),Some(2)),
            ("truncated",vec![0xff],None),
        ] {
            let (mut a, mut b) = (Vec::new(),Vec::new());
            let fa = fast.connect().exchange(&frame,0,&mut a);
            let fb = proved.connect().exchange(&frame,0,&mut b);
            let pair = (a.first().copied(),b.first().copied());
            println!("WIRE {pass} {kind} {pair:?}");
            assert_eq!((fa,fb),(expected.is_some(),expected.is_some()));
            assert_eq!(pair,(expected,expected));
        }
    }
    println!("Three fresh kernel pairs agreed");
}

fn main() {
    if std::env::args().nth(1).as_deref()==Some("guard") {
        let _ = antt_proved::Kernel::open();
        panic!("overflow guard missing");
    }
    std::thread::Builder::new().stack_size(64 << 20).spawn(run).unwrap().join().unwrap();
}
