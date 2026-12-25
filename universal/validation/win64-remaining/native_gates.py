"""Full original Judge binaries plus every individually isolated Windows test."""
import json
import os
import platform
from pathlib import Path
import subprocess
import sys
import capture

BASE=["cargo","test","--release","--locked","-p","antt-judge"]
TARGETS={"lib":["--lib"],"cheap":["--test","antt_judge_cheap"],"door":["--test","antt_judge_door"],
         "rules":["--test","antt_judge_rules_typed"],"sessions":["--test","antt_judge_sessions"]}
# The unchanged 32-run integration corpus is exercised separately by capture.py,
# with full native fixture I/O. Typed new tests are exercised by typed_wire.py.
WINDOWS_GUARDS=(
"machine::near_backing_tests::bounded_near_preserves_lookup_sentinel_and_saves_real_backing",
"raw::tests::native_growing_words_hold_live_reads_and_recover_after_refusal",
"door::windows_entry_tests::ordinary_windows_startup_discloses_a_real_usable_session",
"door::windows_entry_tests::ordinary_public_sessions_refuse_without_poisoning_existing_or_future_owners",
"door::windows_entry_tests::ordinary_public_job_refusal_and_recovery",
"door::windows_entry_tests::actual_win32_job_limits_real_judge_admission_then_recovers",
"door::windows_entry_tests::real_windows_startup_capacity_refusal_then_real_door_and_rest",
"door::windows_entry_tests::actual_machine_memory_retry_and_same_hand_recovery")
def main():
    out=Path(sys.argv[1]).resolve();out.mkdir(parents=True,exist_ok=False)
    receipt={"revision":subprocess.check_output(["git","rev-parse","HEAD"],cwd=capture.BASE,text=True).strip(),
             "host":platform.platform(),"rustflags":os.environ.get("RUSTFLAGS",""),"suites":{}}
    success=True
    for name,target in TARGETS.items():
        path=out/(name+".log")
        code=capture.command(BASE+target+["--","--test-threads=1"],capture.SOURCE,path)
        log=path.read_text(encoding="utf-8",errors="replace")
        import re
        results=re.findall(r"test result: ok\. (\d+) passed; 0 failed; (\d+) ignored",log)
        # Explicitly isolated Windows lib entries are allowed only if each runs below.
        wanted_ignored=len(WINDOWS_GUARDS) if name=="lib" and platform.system()=="Windows" else 0
        valid=code==0 and len(results)==1 and int(results[0][0])>0 and int(results[0][1])==wanted_ignored
        receipt["suites"][name]={"exit":code,"result":results,"valid":valid}
        success &= valid
    if platform.system()=="Windows":
        for test in WINDOWS_GUARDS:
            path=out/(test.replace("::","-")+".log")
            code=capture.command(BASE+["--lib",test,"--","--exact","--ignored","--nocapture"],capture.SOURCE,path)
            log=path.read_text(encoding="utf-8",errors="replace")
            valid=code==0 and f"test {test} ... ok" in log and "1 passed; 0 failed" in log
            receipt["suites"][test]={"exit":code,"valid":valid}
            success &= valid
    (out/"summary.json").write_text(json.dumps(receipt,indent=2)+"\n",encoding="utf-8")
    files=sorted(p for p in out.rglob("*") if p.is_file())
    (out/"SHA256SUMS").write_bytes("".join(f"{capture.digest(p)}  {p.relative_to(out).as_posix()}\n" for p in files).encode())
    print(json.dumps(receipt,indent=2),flush=True)
    return int(not success)
if __name__=="__main__":raise SystemExit(main())
