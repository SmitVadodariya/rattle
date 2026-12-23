"""Capture exact Judge wire data on an isolated copy of the two real fixtures."""
from pathlib import Path
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys

BASE = Path(__file__).resolve().parents[3]
SOURCE = BASE / "antt"
CASE = ("shared::arguments_that_apply_the_hypothesis",
        "the_length_of_each_tail_of_a_long_list_is_found_once")
CARGO = ["cargo", "test", "--release", "--locked", "-p", "antt-judge",
         "--test", "antt_judge_runs"]

def rewrite(root, file, old, new):
    p = root / file
    s = p.read_text(encoding="utf-8")
    if s.count(old) != 1:
        raise RuntimeError(f"expected one anchor in {file}, got {s.count(old)}")
    p.write_bytes(s.replace(old, new).encode("utf-8"))

def overlay(root):
    machine = "kernels/judge/src/machine.rs"
    door = "kernels/judge/src/door.rs"
    client = "kernels/judge/tests/common/mod.rs"
    rewrite(root, machine, "    /// Steps of the wire, and the most bytes of values that were held.", '''
    pub(crate) fn trace_geometry(&self) {
        eprintln!("geometry heap={}/{} stack={}/{} code_words={} near_bits={} far_bits={} hot_bits={} near_taken={} far_taken={} hot_taken={} held={} kept={} machine_cost={:?}",
            self.top, self.heap.len(), self.high, self.stack.len(), self.code,
            self.near.bits, self.far.bits, self.hot.bits, self.near.taken, self.far.taken,
            self.hot.taken, self.held, self.kept.len(), self.cost());
    }

    /// Steps of the wire, and the most bytes of values that were held.''')
    rewrite(root, door, "                said\\n            });\\n            let last = std::mem::replace".replace("\\n", "\n"),
        '''                if said.is_err() || cost.1 > 8_388_608 {
                    eprintln!("task resource={:?} current={} requested={} maximum={} cost={:?}",
                        said.as_ref().err(), self.room, wider, self.most, cost);
                    #[cfg(target_os = "windows")]
                    eprintln!("managed_available={}", crate::raw::windows_managed_available());
                    m.trace_geometry();
                }
                said
            });
            let last = std::mem::replace''')
    rewrite(root, client, "    let items = file.split(", '''
    static SESSION: std::sync::atomic::AtomicUsize = std::sync::atomic::AtomicUsize::new(0);
    let root = std::path::PathBuf::from(std::env::var_os("RATTLE_EVIDENCE").expect("evidence root"));
    let dir = root.join(format!("session-{:03}", SESSION.fetch_add(1, std::sync::atomic::Ordering::Relaxed)));
    std::fs::create_dir(&dir).unwrap();
    std::fs::write(dir.join("input.core.antt"), file).unwrap();
    let mut ordinal = 0usize;
    let items = file.split(''')
    rewrite(root, client, '''        assert!(
            door.exchange(&frame, 0, &mut answer),
            "{}",
            String::from_utf8_lossy(&answer)
        );''', '''        std::fs::write(dir.join(format!("{ordinal:05}.in")), &frame).unwrap();
        let ok = door.exchange(&frame, 0, &mut answer);
        std::fs::write(dir.join(format!("{ordinal:05}.out")), &answer).unwrap();
        std::fs::write(dir.join(format!("{ordinal:05}.open")), if ok { "true" } else { "false" }).unwrap();
        ordinal += 1;
        assert!(ok, "{}", String::from_utf8_lossy(&answer));''')

def command(argv, cwd, out, extra=None):
    env = dict(os.environ, **(extra or {}))
    with out.open("wb") as f:
        cp = subprocess.run(argv, cwd=cwd, stdout=f, stderr=subprocess.STDOUT, env=env)
    return cp.returncode

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def main():
    out = Path(sys.argv[1]).resolve()
    out.mkdir(parents=True, exist_ok=False)
    oracle = SOURCE / "kernels/judge/tests/runs.rs"
    shutil.copy2(oracle, out / "assertions.rs")
    result = {"revision": subprocess.check_output(["git","rev-parse","HEAD"], cwd=BASE, text=True).strip(),
              "host": platform.platform(), "assertions_sha256": digest(oracle), "cases": {}}
    result["toolchain_exit"] = command(["rustc", "-vV"], SOURCE, out/"rustc.txt")
    result["baseline_exit"] = command(CARGO + ["--", "--test-threads=1"], SOURCE, out/"unchanged-corpus.log")
    # The checkout is disposable and private to this CI job. Refuse dirty sources.
    baseline_log = (out/"unchanged-corpus.log").read_text(encoding="utf-8", errors="replace")
    result["baseline_full_pass"] = "32 passed; 0 failed; 0 ignored" in baseline_log
    root = SOURCE
    clean = subprocess.check_output(["git","status","--porcelain","--","antt/kernels/judge"],cwd=BASE)
    if clean.strip():
        raise RuntimeError("dirty Judge sources: refusing diagnostic overlay")
    overlay(root)
    command(["git","diff","--no-color","--","antt/kernels/judge"],BASE,out/"observation-only.patch")
    if digest(root / "kernels/judge/tests/runs.rs") != result["assertions_sha256"]:
        raise RuntimeError("case assertions changed")
    for idx, case in enumerate(CASE):
        d = out / f"case-{idx}"
        d.mkdir()
        flags = [case, "--", "--exact", "--nocapture", "--test-threads=1"]
        code = command(CARGO + flags, root, d/"actual.log", {"RATTLE_EVIDENCE":str(d)})
        log = (d/"actual.log").read_text(encoding="utf-8",errors="replace")
        frames = sorted(d.glob("session-*/*.in"))
        complete = bool(frames) and all(p.with_suffix(".out").is_file() and p.with_suffix(".open").is_file() for p in frames)
        result["cases"][case] = {"args":CARGO+flags, "exit":code, "frames":len(frames),
                                 "complete_io":complete,"executed":"running 1 test" in log}
    (out/"summary.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    files = sorted(p for p in out.rglob("*") if p.is_file())
    (out/"SHA256SUMS").write_bytes("".join(f"{digest(p)}  {p.relative_to(out).as_posix()}\n" for p in files).encode())
    print(json.dumps(result,indent=2), flush=True)
    return int(not result["baseline_full_pass"] or result["baseline_exit"] != 0 or any(v["exit"] != 0 or not v["executed"] or not v["complete_io"] for v in result["cases"].values()))

if __name__ == "__main__":
    raise SystemExit(main())
