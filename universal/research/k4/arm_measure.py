"""Replay the accepted MIR-derived scalar on a hosted ARM64 ISA, with
live operands from the architectural virtual counter. Not a bare-metal claim.
"""
import csv, hashlib, io, json, os, platform, subprocess, sys, zipfile
from pathlib import Path
def require(test,msg):
    if not test:raise ValueError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
payload=Path(sys.argv[1]).read_bytes()
require(sha(payload)=="239b7a9e2bf79f46058cc5d4090075b04db86442d8c93c9a360f6534a57cf493","L2 archive mismatch")
require(platform.machine()=="aarch64" and os.environ.get("RUNNER_ARCH")=="ARM64","not the native ARM64 job")
with zipfile.ZipFile(io.BytesIO(payload)) as a:
    asm=a.read("scalar.s")
    mir=a.read("040-scalar.txt")
    require(sha(asm)=="3f6c0f38fa0c33105a49d4d357a7f5d9b181ac777a37b63e432713bc68b403c0" and sha(mir)=="8d95201437dbc9a8075525cbf1142f3b9a9fea8c54e0eaf021ae18bff401292a","unrecognized scalar")
out=Path("out");out.mkdir(exist_ok=True);(out/"scalar.s").write_bytes(asm)
c=r'''#include <inttypes.h>
#include <stdint.h>
#include <stdio.h>
#include <time.h>
extern uint32_t l2_scalar(uint32_t a,uint32_t b);
static uint64_t timer(void){uint64_t t;__asm__ volatile("isb; mrs %0,cntvct_el0":"=r"(t)::"memory");return t;}
static uint64_t frequency(void){uint64_t f;__asm__ volatile("mrs %0,cntfrq_el0":"=r"(f));return f;}
int main(void){puts("sample,before,after,frequency,a,b,actual");
for(unsigned i=0;i<256;i++){uint64_t lo=timer();struct timespec s={0,1000000};if(nanosleep(&s,0)!=0)return 2;uint64_t hi=timer();
if(hi<=lo){return 3;}
uint32_t a=(uint32_t)lo,b=(uint32_t)(hi-lo),v=l2_scalar(a,b);
printf("%u,%"PRIu64",%"PRIu64",%"PRIu64",%"PRIu32",%"PRIu32",%"PRIu32"\n",i,lo,hi,frequency(),a,b,v);}
return 0;}'''
(out/"driver.c").write_text(c)
subprocess.run(["cc","-O2","-Wall","-Werror","-o",str(out/"run"),str(out/"driver.c"),str(out/"scalar.s")],check=True)
subprocess.run(["readelf","-h",str(out/"run")],stdout=(out/"elf-header.txt").open("w"),check=True)
require("AArch64" in (out/"elf-header.txt").read_text(),"wrong binary ISA")
with (out/"samples.csv").open("w") as f:subprocess.run([str(out/"run")],check=True,stdout=f)
rows=list(csv.DictReader((out/"samples.csv").open()));require(len(rows)==256,"short capture")
freq=set();deltas=set();last=0
for i,row in enumerate(rows):
    n,lo,hi,hz,a,b,y=(int(row[k]) for k in ("sample","before","after","frequency","a","b","actual"))
    require(n==i and lo>=last and hi>lo and hz>0,"clock not monotonic");last=hi
    require(a==(lo&0xffffffff) and b==((hi-lo)&0xffffffff),"not observed inputs")
    require(y==(((a+b)*b)&0xffffffff),"native result mismatch");freq.add(hz);deltas.add(hi-lo)
require(len(freq)==1,"inconsistent CNTFRQ_EL0")
result={"original":"scalar040::scalar","observations":len(rows),"mismatches":0,"counter":"CNTVCT_EL0","counter_frequency_hz":next(iter(freq)),"distinct_deltas":len(deltas),"raw_csv_sha256":sha((out/"samples.csv").read_bytes()),"machine":platform.machine(),"runner_arch":os.environ["RUNNER_ARCH"],"virtualization":subprocess.run(["systemd-detect-virt"],capture_output=True,text=True).stdout.strip() or "unknown","scope":"native ISA on standard hosted runner; virtual counter measures elapsed ticks, not CPU performance; not bare metal, original entry/runtime, or a proof"}
print(json.dumps(result,indent=2));(out/"arm64.json").write_text(json.dumps(result,indent=2)+"\n")
