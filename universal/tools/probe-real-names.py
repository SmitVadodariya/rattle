"""Run a real consumer against the repo's actual mathlib, never a mock namespace."""
from pathlib import Path
import json, os, resource, subprocess, sys, time
root, scratch, executable = map(lambda arg: Path(arg).resolve(), sys.argv[1:])
mathlib = root / "antt/mathlib"
assert (mathlib / "src/Lib.antt").is_file()
manifest = json.loads((mathlib / "antt-project.json").read_text())
scratch.mkdir(parents=True)
src = scratch / "src"
src.mkdir()
manifest["name"] = "portability_probe"
manifest["mounts"] = {name: str((mathlib / path).resolve()) for name, path in manifest["mounts"].items()} | {"mathlib": str(mathlib)}
(scratch / "antt-project.json").write_text(json.dumps(manifest)+"\n")
(src / "Lib.antt").write_text("pub mod Client\nmod Negative\nmod Private\n")
(src / "Client.antt").write_text("pub from mathlib.Names.Computation use Computation\npub from mathlib.Names.ConcaveOn use ConcaveOn\npub from mathlib.Names.Con use Con\nunfoldable pub from mathlib.Names.Con use comap\nunfoldable pub from mathlib.Names.Con.Quotient use unwrap\n")
(src / "Negative.antt").write_text("from mathlib.Names.Con use missingPortabilitySentinel\n")
(src / "Private.antt").write_text("from mathlib.Names.PortableCon use Con\n")
env = dict(os.environ, ANTT_CACHE_DIR=str(scratch/"cache"))
def check(name, seconds):
    log = scratch / (name+".log")
    with log.open("wb") as out:
        result = subprocess.run(["timeout","--kill-after=30s",str(seconds)+"s",str(executable),"check","src/"+name+".antt"],cwd=scratch,env=env,stdout=out,stderr=subprocess.STDOUT)
    tail = log.read_bytes()[-2500:].decode(errors="replace")
    print(name, "exit", result.returncode, "\n"+tail, flush=True)
    return result.returncode, tail
start = time.monotonic()
result, _ = check("Client", 50*60)
print("positive elapsed seconds:", round(time.monotonic()-start, 2), "child peak RSS KiB:", resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)
if result:
    sys.exit("The real consumer did not pass. Structural proof and native path result are separate.")
code, reason = check("Negative", 12*60)
if code == 0 or code in (124,137) or "missingPortabilitySentinel" not in reason:
    sys.exit("Negative-control failure not specific to the missing declaration.")
code, reason = check("Private", 5*60)
if code == 0 or code in (124,137) or "PortableCon" not in reason:
    sys.exit("Unexpected direct visibility or inconclusive private-name control.")
print("Real outer and nested imports passed; missing-name negative control rejected.")
