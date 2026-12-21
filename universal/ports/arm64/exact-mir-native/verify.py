#!/usr/bin/env python3
"""Run the bounded ARM64 lowering gate natively and retain each raw observation."""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import shlex
import subprocess
import sys
from zipfile import ZipFile

BASE = "ba5f471b7ca362dd243f1d0aea97f0e78fbbb5bc"
HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
OUT = ROOT/"exact-mir-native-evidence"
MIR_NAMES = ("branch", "import_case", "unresolved", "wrong_type")
INPUT_SHA = {
    "branch": "c920cc2d27e2b2d75ec8ea078cd1e4f17a82cf105cb930b8a2d187afb8191519",
    "import_case": "518deef3b6090e01684afde298f33bc9bd7723634771346718de5476719c003f",
    "unresolved": "4621d02943802d3410762f2127ba8d612d9a41cd63024422458a1153c036e13e",
    "wrong_type": "c24e52e543637e16ee913943c6e21f4d3cc109210d194949140c5ad1bad4c0d7",
}
ZIPS = {
    "aarch64": "4bd265cc332d62988d99b6e7e9ed25b93084786865ff54b73a87973efd1887a9",
    "x86_64": "7293e3d6a36db7e140ddb9a95834559fddb307ceda22b9460fae8519903db98e",
}

def digest(content):
    return sha256(content).hexdigest()

def need(ok, message):
    if not ok:
        raise RuntimeError(message)

def command(name, argv, expected_status=0):
    trace = OUT/"commands"/name
    argv = [os.fspath(x) for x in argv]
    trace.with_suffix(".command").write_text(shlex.join(argv)+"\n")
    try:
        run = subprocess.run(argv,cwd=ROOT,capture_output=True,timeout=60,check=False)
        stdout,stderr,status = run.stdout,run.stderr,run.returncode
    except subprocess.TimeoutExpired as exc:
        stdout,stderr,status = exc.stdout or b"", (exc.stderr or b"")+b"\njob command timeout\n", 124
    trace.with_suffix(".stdout").write_bytes(stdout)
    trace.with_suffix(".stderr").write_bytes(stderr)
    trace.with_suffix(".status").write_text(f"{status}\n")
    if status != expected_status:
        print(stderr.decode(errors="replace"),file=sys.stderr)
        raise RuntimeError(f"{name} status {status} expected {expected_status}")
    return stdout,stderr

def collect_input():
    src = ROOT/"universal/evidence/arm64-core-mir-recovery"
    archives = {arch:src/f"core-mir-{arch}.zip" for arch in ZIPS}
    for arch,path in archives.items():
        need(digest(path.read_bytes()) == ZIPS[arch],f"{arch} original archive digest mismatch")
    with ZipFile(archives["aarch64"]) as arm, ZipFile(archives["x86_64"]) as x64:
        for item in MIR_NAMES:
            for dirname,ext in (("cases",".rt"),("mir",".antt")):
                name = f"portable/{dirname}/{item}{ext}"
                original = arm.read(name)
                need(original==x64.read(name),f"original receipt mismatch for {name}")
                (OUT/"input"/(item+ext)).write_bytes(original)
                if dirname=="mir":
                    need(digest(original)==INPUT_SHA[item],f"exact MIR digest mismatch for {item}")
        marker = arm.read("portable/core-named.sha256")
        need(marker==x64.read("portable/core-named.sha256"),"Core digest mismatch")
        (OUT/"input"/"core-named.sha256").write_bytes(marker)

def changed(text, a, b):
    need(text.count(a)==1,f"mutation marker not present exactly once: {a}")
    return text.replace(a,b,1)

def main():
    need(platform.system()=="Linux" and platform.machine()=="aarch64","known native Linux ARM64 runner required")
    for child in ("commands","input","generated","expected"):
        (OUT/child).mkdir(parents=True,exist_ok=True)
    command("host",["uname","-a"])
    cc_host,_ = command("compiler-host",["gcc","-dumpmachine"])
    need(cc_host.strip() == b"aarch64-linux-gnu","host GCC is not the expected native compiler")
    command("compiler-version",["gcc","--version"])
    revision,_ = command("revision",["git","rev-parse","HEAD"])
    collect_input()
    py = [sys.executable,HERE/"emit.py"]
    gen = OUT/"generated"
    inp = OUT/"input"
    for name in ("branch","import_case"):
        command(f"emit-{name}",[*py,inp/f"{name}.antt",gen/f"{name}.S"])
    original = (inp/"branch.antt").read_text(encoding="utf-8")
    branch_mutant = changed(original,"(M.constant M.bool 1)","(M.constant M.bool 0)")
    (inp/"branch-changed.antt").write_text(branch_mutant,encoding="utf-8")
    command("emit-changed",[*py,inp/"branch-changed.antt",gen/"branch-changed.S"])
    controls = {
        "unresolved": None,
        "wrong_type": None,
        "missing_target": ("(M.function 18060 [])","(M.function 18160 [])","unadmitted static target"),
        "bad_scalar": ("(M.constant M.bool 1)","(M.constant M.bool 2)","invalid scalar constant"),
        "uninitialized_cell": ("(M.deref (M.copy 4) M.bool) (M.copy 0)","(M.deref (M.copy 5) (M.int M.u8)) (M.copy 1)","uninitialized storage"),
        "closed_lifetime": ("(M.assign 3 (M.operand (M.copy 7)))","(M.assign 3 (M.load (M.deref (M.copy 5) (M.int M.u8))))","out of lexical lifetime"),
        "undefined_after_join": ("(M.assign 7 (M.operand (M.copy 10)))","(M.assign 10 (M.operand (M.copy 10)))","uninitialized scalar operand"),
        "loop_not_in_subset": ("(M.exit 1)","(M.loop M.skip)","unsupported term: M.loop"),
        "trailing_term": ("M.skip)} ∷ []}\n","M.skip)} ∷ []} trailing\n","unexpected trailing tokens"),
    }
    for name,mutation in controls.items():
        path = inp/f"{name}.antt"
        token = b"not emitted:"
        if name == "trailing_term":
            path.write_text(original.rstrip()+" trailing\n",encoding="utf-8")
            token = mutation[2].encode()
        elif mutation is not None:
            a,b,diagnostic = mutation
            path.write_text(changed(original,a,b),encoding="utf-8")
            token = diagnostic.encode()
        out = gen/f"{name}.S"
        stdout,stderr = command(f"refuse-{name}",[*py,path,out],2)
        need(not stdout and token in stderr and not out.exists(),f"untrustworthy refusal: {name}")
    command("oracle",[sys.executable,HERE/"oracle.py",OUT/"expected"])
    expected = {e:(OUT/"expected"/f"{e}.bin").read_bytes() for e in ("original","changed")}
    results = {}
    for mode,branch in (("original","branch"),("changed","branch-changed")):
        binary = gen/f"{mode}.elf"
        command(f"link-{mode}",["gcc","-std=c11","-O2","-Wall","-Wextra","-Werror","-no-pie","-Wl,-z,noexecstack",
                HERE/"driver.c",gen/f"{branch}.S",gen/"import_case.S","-o",binary])
        headers,_ = command(f"elf-{mode}",["readelf","-h","-l","-W",binary])
        need(b"AArch64" in headers and b"EXEC" in headers,"not native AArch64 ELF executable")
        for function,instructions in {
            "18060": {"cbz", "b", "ldrb", "strb", "ret"},
            "18061": {"bl", "ldrb", "strb", "ret"},
            "18064": {"ldrb", "strb", "ret"},
            "18065": {"bl", "ldrb", "strb", "ret"},
        }.items():
            view,_ = command(f"disassemble-{mode}-{function}",["objdump","-d","--disassemble=rattle_"+function,binary])
            need(b"<rattle_"+function.encode()+b">:" in view,"missing generated function")
            for inst in instructions:
                need(re.search(rb"\b"+inst.encode()+rb"\s+",view),f"missing instruction {inst}")
            if "bl" in instructions:
                other = {"18061":b"18060","18065":b"18064"}[function]
                need(re.search(rb"\bbl\s+[0-9a-f]+\s+<rattle_"+other+rb">",view),"wrong direct-call target")
        timing = OUT/"commands"/f"execute-{mode}.time"
        raw,stderr = command(f"execute-{mode}",["/usr/bin/time","-v","-o",timing,binary])
        rss = re.search(r"Maximum resident set size \(kbytes\):\s+(\d+)",timing.read_text())
        need(rss is not None and 0<int(rss[1])<100000,f"unexpected target RSS for {mode}")
        need(not stderr and raw==expected[mode],f"mismatched exhaustive bytes for {mode}")
        results[mode] = {"bytes":len(raw),"first_entries":list(raw[:2]),"sha256":digest(raw),
                         "binary_sha256":digest(binary.read_bytes()),"max_rss_kib":int(rss[1])}
    original_out = (OUT/"commands"/"execute-original.stdout").read_bytes()
    changed_out = (OUT/"commands"/"execute-changed.stdout").read_bytes()
    need(original_out[:2] == b"\x07\x13" and changed_out[:2] == b"\x02\x13" and original_out[1:] == changed_out[1:],"mutation did not change only the intended entry")
    receipt = {"status":"verified","architecture":"aarch64","commit":revision.decode().strip(),
               "input_base":BASE,"raw_input_sha256":INPUT_SHA,"archives_sha256":ZIPS,
               "observations_per_binary":2+2*256*256+256,
               "control_status":{name:2 for name in controls},"results":results}
    (OUT/"receipt.json").write_text(json.dumps(receipt,indent=2,sort_keys=True)+"\n")
    print(json.dumps(receipt,indent=2,sort_keys=True))

if __name__ == "__main__":
    main()
