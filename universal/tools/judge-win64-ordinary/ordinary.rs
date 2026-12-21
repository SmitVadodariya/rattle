// SPDX-License-Identifier: Apache-2.0
//! Black-box tests of the ordinary non-test native Windows Judge.
#![cfg(all(target_os="windows",target_arch="x86_64",target_env="msvc"))]
#![allow(unsafe_code)] // Narrow standalone Win32 test harness; not the ordinary Judge.
use antt_judge::Kernel;
use std::{ffi::c_void,mem::size_of,ptr::null_mut};
type Handle=*mut c_void;
const CASE:[u8;15]=[99,0x80,0x80,0x40,5,1,4,0,0,0,0,0,1,0,0];
const UNAVAILABLE:[u8;9]=[3,7,0,0,0,0,0,0,0];
const PROCESS_MEMORY:u32=0x100;
const EXTENDED:i32=9;

#[repr(C)]
#[derive(Default)]
struct Basic {a:i64,b:i64,flags:u32,min:usize,max:usize,count:u32,aff:usize,priority:u32,scheduling:u32}
#[repr(C)]
#[derive(Default)]
struct Extended {basic:Basic,io:[u64;6],process:usize,job:usize,peak_process:usize,peak_job:usize}
#[repr(C)]
#[derive(Default)]
struct Proc {
    bytes:u32,faults:u32,peak_ws:usize,ws:usize,peak_paged:usize,paged:usize,peak_nonpaged:usize,nonpaged:usize,
    page:usize,peak_page:usize,private_commit:usize,
}
const _:()={assert!(size_of::<Extended>()==144);assert!(size_of::<Proc>()==80);};
#[link(name="kernel32")]
unsafe extern "system" {
    fn CreateJobObjectW(attrs:*mut c_void,name:*const u16)->Handle;
    fn SetInformationJobObject(job:Handle,kind:i32,info:*const c_void,len:u32)->i32;
    fn QueryInformationJobObject(job:Handle,kind:i32,info:*mut c_void,len:u32,used:*mut u32)->i32;
    fn AssignProcessToJobObject(job:Handle,process:Handle)->i32;
    fn GetCurrentProcess()->Handle;
    fn K32GetProcessMemoryInfo(process:Handle,info:*mut Proc,bytes:u32)->i32;
    fn CloseHandle(handle:Handle)->i32;
}
fn ok(value:i32,what:&str){assert_ne!(value,0,"{what}: {}",std::io::Error::last_os_error());}
fn private_commit()->usize {
    let mut value=Proc {bytes:size_of::<Proc>() as u32,..Default::default()};
    // SAFETY: this process's pseudohandle and a writable native ABI record.
    ok(unsafe{K32GetProcessMemoryInfo(GetCurrentProcess(),&mut value,size_of::<Proc>() as u32)},"process commit");
    value.private_commit
}
struct Job(Handle);
impl Job {
    fn new()->Self {
        // SAFETY: anonymous Job, no outside process and no inherited handle.
        let h=unsafe{CreateJobObjectW(null_mut(),std::ptr::null())};
        ok(i32::from(!h.is_null()),"create disposable Job");
        Self(h)
    }
    fn restrict_process(&self,bytes:usize) {
        let mut lim=Extended::default();
        lim.basic.flags=PROCESS_MEMORY;
        lim.process=bytes;
        let len=size_of::<Extended>() as u32;
        // SAFETY: test-owned Job and correctly sized ABI records.
        ok(unsafe{SetInformationJobObject(self.0,EXTENDED,(&raw const lim).cast(),len)},"set Job process commit");
        let mut got=Extended::default();
        let mut seen=0;
        ok(unsafe{QueryInformationJobObject(self.0,EXTENDED,(&raw mut got).cast(),len,&mut seen)},"verify Job process commit");
        assert_eq!(seen,len);
        assert_eq!(got.basic.flags & PROCESS_MEMORY,PROCESS_MEMORY);
        assert_eq!(got.process,bytes);
    }
    fn attach(&self) {
        // SAFETY: only the separate test process is put in its own Job.
        ok(unsafe{AssignProcessToJobObject(self.0,GetCurrentProcess())},"attach disposable Job");
    }
}
impl Drop for Job {fn drop(&mut self){ok(unsafe{CloseHandle(self.0)},"close disposable Job")}}
fn proof(k:&Kernel)->Vec<u8> {
    let mut d=k.connect();
    let mut out=vec![1,2];
    assert!(d.exchange(&CASE,0,&mut out));
    assert_eq!(&out[..2],&[1,2]);
    out.split_off(2)
}

#[test]
fn normal_linked_windows_judge_serves_and_releases() {
    let initial=private_commit();
    let k=Kernel::open();
    let open=private_commit();
    let a=proof(&k);
    assert_eq!(a.first(),Some(&0),"ordinary native proof: {a:?}");
    assert_eq!(a,proof(&k));
    let mut d=k.connect();
    drop(k);
    let mut out=Vec::new();
    assert!(d.exchange(&CASE,0,&mut out));assert_eq!(out,a);
    let held=private_commit();
    drop(d);
    let end=private_commit();
    assert!(open>=initial+(12<<20),"first real Hand was not ready at startup");
    assert!(held>end+(12<<20),"last Arc did not retire ordinary backing");
    println!("ordinary_windows_proof=true feature_preflight={} commit_before={initial} commit_after_open={open} commit_with_door_only={held} commit_after_last_door={end}",cfg!(feature="win-budget-preflight"));
}

#[test]
#[ignore="run alone; disposable Windows Job assignment is permanent"]
fn ordinary_windows_job_limit_refuses_then_real_proof_works() {
    let job=Job::new();
    let prior=private_commit();
    let low=(prior+(6<<20)+4095)&!4095;
    job.restrict_process(low);
    job.attach();
    let denied=Kernel::open();
    assert_eq!(proof(&denied),UNAVAILABLE);
    drop(denied);
    let after_denied=private_commit();
    assert!(after_denied<low);
    let raised=low+(96<<20);
    job.restrict_process(raised);
    let k=Kernel::open();
    let positive=proof(&k);
    assert_eq!(positive.first(),Some(&0),"{positive:?}");
    let activated=private_commit();
    assert!(activated>=after_denied+(12<<20));
    drop(k);
    let retired=private_commit();
    assert!(activated>retired+(12<<20));
    println!("ordinary_windows_job_refusal=true ordinary_windows_job_recovery=true low_job={low} high_job={raised} commit_after_refusal={after_denied} commit_after_admission={activated} commit_after_retirement={retired}");
}
