// SPDX-License-Identifier: Apache-2.0
//! Native gate test. Exact budget and opening/early refusal source, no checker.
#![cfg(all(windows, target_arch="x86_64", target_env="msvc", feature="win-budget-preflight"))]
#![allow(unused_variables)]
use std::ffi::c_void;
use std::mem::size_of;
use std::ptr::{NonNull, null, null_mut};
use std::sync::Arc;
mod windows_budget;
use windows_budget::{ImmediateJob, Observation, block_unported_startup};

struct Session;
struct Kernel(Option<Arc<Session>>);
struct Door { session: Option<Arc<Session>> }
#[repr(u8)]
enum Limit { Memory = 7 }
include!("entry.rs");
type Handle=*mut c_void;
const MIB:usize=1<<20;
const CAP:usize=64*MIB;
const OVERSIZE:usize=96*MIB;
const EXTENDED_LIMITS:i32=9;
const PROCESS_MEMORY_LIMIT:u32=0x100;
const JOB_MEMORY_LIMIT:u32=0x200;
const COMMIT:u32=0x1000;
const RESERVE:u32=0x2000;
const RELEASE:u32=0x8000;
const READ_WRITE:u32=4;
#[repr(C)]
#[derive(Default)]
struct BasicLimits { process_time:i64, job_time:i64, flags:u32, min_working_set:usize,max_working_set:usize,max_processes:u32,affinity:usize,priority_class:u32,scheduling_class:u32 }
#[repr(C)]
#[derive(Default)]
struct ExtendedLimits { basic:BasicLimits,io:[u64;6],process:usize,job:usize,peak_process:usize,peak_job:usize }
const _:()=assert!(size_of::<ExtendedLimits>()==144);
#[link(name="kernel32")]
unsafe extern "system" {
    fn CreateJobObjectW(attributes:*const c_void,name:*const u16)->Handle;
    fn GetCurrentProcess()->Handle;
    fn GetLastError()->u32;
    fn CloseHandle(handle:Handle)->i32;
    fn SetInformationJobObject(h:Handle,class:i32,p:*const c_void,n:u32)->i32;
    fn AssignProcessToJobObject(h:Handle,p:Handle)->i32;
    fn IsProcessInJob(p:Handle,h:Handle,b:*mut i32)->i32;
    fn VirtualAlloc(at:*mut c_void,len:usize,kind:u32,prot:u32)->*mut c_void;
    fn VirtualFree(at:*mut c_void,len:usize,kind:u32)->i32;
}
fn ns(ok:i32,name:&str){ assert_ne!(ok,0,"{name}: native code {}",unsafe{GetLastError()}); }
struct Job(NonNull<c_void>);
impl Job {
    fn enter(cap:Option<usize>)->Self{
        let h=Self(NonNull::new(unsafe{CreateJobObjectW(null(),null())}).unwrap());
        if let Some(cap)=cap {
            let mut x=ExtendedLimits::default();
            x.basic.flags=PROCESS_MEMORY_LIMIT|JOB_MEMORY_LIMIT;
            x.process=cap;x.job=cap;
            ns(unsafe{SetInformationJobObject(h.0.as_ptr(),EXTENDED_LIMITS,(&raw const x).cast(),size_of::<ExtendedLimits>() as u32)},"configure dedicated Job");
        }
        ns(unsafe{AssignProcessToJobObject(h.0.as_ptr(),GetCurrentProcess())},"nest dedicated Job");
        assert!(h.contains());
        h
    }
    fn contains(&self)->bool {
        let mut f=0;
        ns(unsafe{IsProcessInJob(GetCurrentProcess(),self.0.as_ptr(),&mut f)},"query exact Job");
        f!=0
    }
}
impl Drop for Job {fn drop(&mut self){ns(unsafe{CloseHandle(self.0.as_ptr())},"close owned Job");}}
fn observed()->Observation{
    let s=block_unported_startup().0.expect("native read-only budget query");
    assert!(s.user_va_span>s.allocation_granularity as usize);
    assert!(s.private_commit>0);
    assert!(s.page_size>0 && s.allocation_granularity>=s.page_size);
    s
}
fn check_open_refusal(){
    let Kernel(session)=Kernel::open();
    assert!(session.is_none());
    let mut door=Door{session};
    let mut bytes=vec![0x5a,0xa5];
    for i in 1..=2 {
        assert!(door.exchange(&[],0,&mut bytes));
        assert_eq!(&bytes[..2],[0x5a,0xa5]);
        assert_eq!(&bytes[(2+(i-1)*9)..(2+i*9)],&[3,7,0,0,0,0,0,0,0]);
    }
    println!("budget_gate no_session=true original_unavailable_wire=030700000000000000 repeated_requests=2 prefix_preserved=true");
}
fn real_denial() -> u32 {
    let p=unsafe{VirtualAlloc(null_mut(),OVERSIZE,RESERVE|COMMIT,READ_WRITE)};
    if !p.is_null() {
        ns(unsafe{VirtualFree(p,0,RELEASE)},"release unexpected test success");
        panic!("outer Job did not enforce its measured commit cap");
    }
    let e=unsafe{GetLastError()};
    assert!(matches!(e,8|1455|1816),"unexpected denial classification {e}");
    let small=unsafe{VirtualAlloc(null_mut(),MIB,RESERVE|COMMIT,READ_WRITE)};
    assert!(!small.is_null(),"bounded commitment under same Job must pass");
    ns(unsafe{VirtualFree(small,0,RELEASE)},"release bounded test allocation");
    e
}
fn main(){
    match std::env::args().nth(1).as_deref(){
        Some("--nested")=>{
            let outer=Job::enter(Some(CAP));
            let initial=observed();
            assert_eq!(initial.immediate_job_at_observation,Some(ImmediateJob{configured_process_commit:Some(CAP),configured_job_commit:Some(CAP)}));
            println!("budget_gate direct_process_cap={} direct_job_cap={} page={} allocation_granularity={} user_va_span={} private_commit={}",CAP,CAP,initial.page_size,initial.allocation_granularity,initial.user_va_span,initial.private_commit);
            check_open_refusal();
            let inner=Job::enter(None);
            assert!(outer.contains()&&inner.contains());
            let nested=observed();
            let visible=nested.immediate_job_at_observation.expect("in immediate Job");
            assert_eq!(visible, ImmediateJob{configured_process_commit:None,configured_job_commit:None});
            let e=real_denial();
            check_open_refusal();
            println!("budget_gate nested_memberships=2 immediate_process_cap=unreported immediate_job_cap=unreported outer_committed_cap={} request_refused={} win32_error={} bounded_1MiB_pass=true effective_headroom=not_claimed",CAP,OVERSIZE,e);
        },
        None=>{
            let s=observed();
            println!("budget_gate inherited_job_member={} page={} allocation_granularity={}",s.immediate_job_at_observation.is_some(),s.page_size,s.allocation_granularity);
            check_open_refusal();
            let done=std::process::Command::new(std::env::current_exe().unwrap()).arg("--nested").status().unwrap();
            assert!(done.success(),"nested native test failed {done}");
        },
        _=>std::process::abort(),
    }
}
