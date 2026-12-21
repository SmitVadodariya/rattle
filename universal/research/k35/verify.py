"""Rebuild, run the standalone commands, and record raw independent process evidence."""
from pathlib import Path
import argparse
import importlib.util
import json
import platform
from subprocess import run
import zipfile

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("rattle_scoped_compile",ROOT / "compile.py")
compiler = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compiler)
PINS = {
    "exact": "b90c19b57f5151edbae5ea25e0356745103ef8667eedfee32068babe6cf62874",
    "wrong": "dabefb80cd1a637e2ba444443a0c1ff30f835906c9d452736cd97967eb24fd7f",
}

def require(ok, why):
    if not ok:
        raise RuntimeError(why)

def verify(out):
    out.mkdir(parents=True, exist_ok=False)
    compiler.main(out)
    with compiler.load("oracle") as source, compiler.load("x64") as target:
        base = target.read("lent.wasm")
        tampered = base[:-1] + bytes([base[-1] ^ 1])
        try:
            compiler.compile_command(tampered, False)
        except ValueError as exc:
            require(str(exc) == "not the exact K34 module", "unexpected refusal")
            (out / "tamper.stderr.txt").write_text(str(exc) + "\n")
        else:
            raise RuntimeError("different bridge source accepted")
        for file in compiler.WITNESSES:
            (out / file).write_bytes(source.read(file))
        native = source.read("summary.tsv")
        (out / "original-native-and-interp.tsv").write_bytes(native)
        for note in ("exact.native.out","exact.native.err","wrong.native.out","wrong.native.err","exact.interp.out","exact.interp.err","wrong.interp.out","wrong.interp.err"):
            (out / note).write_bytes(source.read(note))
        (out / "original-k34.wasm").write_bytes(base)
    matched = {}
    for row in native.decode().splitlines():
        name, exit_, interp = row.split("\t")
        by = (out / (name + ".wasm")).read_bytes()
        require(compiler.digest(by) == PINS[name], name + " output binary digest")
        p = run(["node", "--no-warnings", str(ROOT / "run.cjs"), str(out / (name + ".wasm"))], capture_output=True, timeout=20)
        (out / (name + ".wasi.stdout")).write_bytes(p.stdout)
        (out / (name + ".wasi.stderr")).write_bytes(p.stderr)
        require(p.returncode == int(exit_) and interp == f"returned {p.returncode}",name + " native/interpreter parity")
        require(p.stdout == p.stderr == b"", name + " unexpected process output")
        matched[name] = {"native_exit":int(exit_),"interpreter":interp,"wasi_exit":p.returncode,"stdout_bytes":len(p.stdout),"stderr_bytes":len(p.stderr)}
    exact, wrong = ((out/(s+".wasm")).read_bytes() for s in ("exact","wrong"))
    require(len(exact)==len(wrong) and [(a,b) for a,b in zip(exact,wrong) if a!=b]==[(2,3)],"not just expectation change")
    result = {"platform":platform.platform(),"machine":platform.machine(),"node":run(["node","--version"],check=True,capture_output=True,text=True).stdout.strip(),"results":matched,"wrong_expectation_diff_bytes":1,"pin_refusal":True}
    (out / "results.json").write_text(json.dumps(result,indent=2) + "\n")
    print(json.dumps(result))

if __name__ == "__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("output",type=Path)
    verify(ap.parse_args().output)
