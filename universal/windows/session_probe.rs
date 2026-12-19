// Integration harness. The two dependencies compile without cfg(test).
use antt_judge::Kernel;
use antt_values::{Session, Worker};
use std::ffi::c_void;
use std::hint::black_box;

#[repr(C)]
#[derive(Default)]
struct Counters {
    size: u32,
    faults: u32,
    peak_working: usize,
    working: usize,
    peak_paged: usize,
    paged: usize,
    peak_nonpaged: usize,
    nonpaged: usize,
    commit: usize,
    peak_commit: usize,
    private: usize,
}

#[allow(unsafe_code)]
#[link(name = "kernel32")]
unsafe extern "system" {
    fn GetCurrentProcess() -> *mut c_void;
    fn K32GetProcessMemoryInfo(p: *mut c_void, info: *mut Counters, size: u32) -> i32;
}

#[allow(unsafe_code)]
fn sample(n: usize, phase: &str) -> usize {
    let size = size_of::<Counters>() as u32;
    let mut c = Counters { size, ..Counters::default() };
    // SAFETY: the process pseudo-handle remains valid and the output has the specified size.
    assert_ne!(unsafe { K32GetProcessMemoryInfo(GetCurrentProcess(), &mut c, size) }, 0);
    println!("MEM {n} {phase} {} {} {} {}", c.private, c.working, c.peak_commit, c.peak_working);
    c.private
}

#[test]
fn retained_sessions() {
    // Same typed equality as antt/kernels/judge/tests/cheap.rs.
    const FRAME: [u8; 15] = [99, 0x80, 0x80, 0x40, 5, 1, 4, 0, 0, 0, 0, 0, 1, 0, 0];
    let baseline = sample(0, "start");
    for count in [1,2,4,8,4,2,1] {
        let mut pool = vec![];
        for _ in 0..count {
            let kernel = Kernel::open();
            // This frame defines local indices. Each replay needs fresh wire state.
            // Keep the kernel alive to retain the session and reuse its idle hand.
            for iteration in 0..64 {
                let mut door = kernel.connect();
                let mut reply = Vec::new();
                assert!(door.exchange(&FRAME, 0, &mut reply), "exchange {iteration}: {reply:?}");
                assert_eq!(reply.first(), Some(&0));
            }
            pool.push(kernel);
        }
        let live = sample(count, "judge");
        black_box(&pool);
        drop(pool);
        let end = sample(count, "drop");
        assert!(end < live && end <= baseline + (16 << 20));
    }
    for count in [1,2,4,2,1] {
        let mut pool = vec![];
        for _ in 0..count {
            let session = Session::new();
            let mut worker = Worker::new(&session);
            assert!(worker.has_room());
            pool.push((session,worker));
        }
        let live = sample(count, "values");
        black_box(&pool);
        drop(pool);
        let end = sample(count, "drop");
        assert!(end < live && end <= baseline + (16 << 20));
    }
    println!("Session sweep complete");
}
