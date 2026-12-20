"""076–077. Local research audit. No network requests, workflow dispatch or compiler build."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from relay_wait import local_source
from check_archive import EVIDENCE, HERE, members, require, trial

ROOT = HERE.parents[1]
U = ROOT/"universal"
# Do not run arbitrary commands from a receipt or discover executable files by glob.
NODE = """
003-wasm-smoke 004-wasm 005-wasm-memory 006-wasm-store 007-wasm-control 008-wasm-i64
009-wasm-differential 010-wasm-mutation 011-wasm-survivors 012-wasm-calls 013-rv64m-wasm
014-rv64i 015-arm64-cross 016-arm64-loop 017-cross-loop 018-abi 020-extrema 021-provenance
022-simd 027-sc-litmus 028-tso-litmus 029-atomic-cas 030-wasm-atomics 031-wasm-contention
033-cross-atomics 034-message-passing 036-vector 038-tail-coverage 039-scalar-oracle
040-compare-scalar 042-reduced-width
""".split()
OTHER = """
research/025-rounding.py research/048-export-test.py standalone/check_layout.py
memory/051-relay-model.py tools/043-rvv.py evidence/verified-models/verify.py
evidence/verified-models/test_verify.py evidence/050-verify.py evidence/relay/verify.py
evidence/053-verify.py evidence/054-055-verify.py standalone/check_mutations.cjs
standalone/check_equivalence.cjs
""".split()
CROSS = [tool for arch in ("aarch64","riscv64") for tool in
         (arch+"-linux-gnu-as",arch+"-linux-gnu-ld","qemu-"+arch)]


def execute(command, cwd=ROOT, trace=False):
    env = os.environ.copy()
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("PYTHONOPTIMIZE",None)
    env.pop("GITHUB_ACTIONS",None)
    if trace:
        # 031 uses this switch to save its local trace. Only this child sees it.
        env["GITHUB_ACTIONS"] = "true"
    proc = subprocess.run(command, cwd=cwd, env=env, capture_output=True, text=True, timeout=240)
    if proc.returncode:
        sys.stderr.write(proc.stdout+proc.stderr)
        proc.check_returncode()
    return proc.stdout+proc.stderr


def concurrency(tmp):
    print(execute(["gcc","--version"]).splitlines()[0])
    relay = local_source(tmp)
    for source in ("research/035-concurrent.c", relay.name):
        for opt in ("-O0", "-O3"):
            binary = tmp/"host-test"
            execute(["gcc","-std=c11",opt,"-Wall","-Wextra","-Werror","-pthread",
                     "-fsanitize=undefined","-fno-sanitize-recover=undefined",
                     U/source if source.startswith("research/") else relay,"-o",binary])
            output = execute([binary],tmp)
            if source.startswith("research/"):
                trial(output)
            else:
                require(output=="rounds=100000 stale=0\n","relay")
            print(source,opt,output.strip().replace("\n"," / "),flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archives",type=Path)
    parser.add_argument("--logs",type=Path)
    parser.add_argument("--gcc",action="store_true",help="also compile the Linux C tests with UBSan")
    parser.add_argument("--require-targets",action="store_true",help="fail if any local target was skipped")
    args = parser.parse_args()
    require(sys.flags.optimize==0, "enable Python assertions")
    require({p.stem for p in (U/"research").glob("*.cjs")}==set(NODE), "review fixture list")
    print("Host",os.uname().sysname,os.uname().machine,"Python",sys.version.split()[0],
          "Node",execute(["node","--version"]).strip())
    print("Archives",bool(args.archives),"logs",bool(args.logs),"GCC",args.gcc)
    skips = Counter()
    passed = []

    def run(script,*extra,cwd=ROOT,trace=False):
        interpreter = "node" if script.endswith(".cjs") else sys.executable
        text = execute([interpreter, U/script, *extra],cwd,trace)
        omitted = [line for line in text.splitlines() if line.startswith("SKIP ")]
        for line in omitted:
            print(script,line)
            skips[script] += 1
        passed.append(script)
        print("PASS" if not omitted else "PARTIAL",script,flush=True)

    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        (tmp/"evidence").mkdir()
        for stem in NODE:
            script = f"research/{stem}.cjs"
            if stem.startswith("031-"):
                run(script,cwd=tmp,trace=True)
                run("research/032-replay.py",tmp/"evidence/031-results.json")
            else:
                run(script)
        missing = [tool for tool in CROSS if not shutil.which(tool)]
        if missing:
            print("019 and 024 fresh runs omitted, missing",", ".join(missing))
        else:
            run("research/019-emulate.py")
            run("research/024-loop.py")
        for script in OTHER:
            run(script)
        run("evidence/check-scalar-stdout.cjs","--self-test")
        archives = []
        if args.archives:
            directory = args.archives.resolve()
            archives = ["--archives",directory]
            rows = json.loads((EVIDENCE/"066-abi.json").read_bytes())
            receipt, = [r["abiZIP"] for r in rows if r.get("abiZIP",[None])[0]==17305826776]
            rust = tmp/"rust.stdout"
            rust.write_bytes(members(directory,receipt)["043/rust.stdout"])
            for script in ("research/040-compare-scalar.cjs","evidence/044-check.cjs",
                           "evidence/check-scalar-stdout.cjs"):
                run(script,rust)
            run("tools/verify-recovered-046.py",directory/"17305826776.zip",
                EVIDENCE/"native-arm-50477306319-1.zip")
            run("standalone/check_targets.py",directory)
        logs = ["--logs",args.logs.resolve()] if args.logs else []
        run("standalone/replay.py",*archives,*logs)
        run("standalone/check_coverage.py",*archives,*(["--gcc"] if args.gcc else []))
        if args.gcc:
            concurrency(tmp)
    print("Script invocations",len(passed),"including",len(skips),"partial scripts,",
          sum(skips.values()),"explicit target skips")
    if args.require_targets:
        require(not skips and not missing,"incomplete fresh cross-target coverage")
    print("Audit finished with target omissions" if skips or missing else "Audit finished")


if __name__=="__main__":
    main()
