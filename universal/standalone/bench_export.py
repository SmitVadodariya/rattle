"""075. Time full Linux ZIP builds with many directory links in one temporary Git tree."""
from argparse import ArgumentParser
from contextlib import chdir, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import runpy
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from zipfile import ZipFile

WINDOWS = Path(__file__).resolve().parents[1]/"windows"
sys.path.insert(0, str(WINDOWS))
BASE = "aad8f7d2811cc7c840ebdab45689b2a8aa23c006"
OLD = "85d2595660acf551bcfc17cdcc84f3459f0469368915986cf52dc89d9ecbd6d2"


def git(*args):
    subprocess.run(["git",*args],check=True,timeout=30)


def commit():
    git("add","-u")
    git("-c","user.name=Fixture","-c","user.email=fixture@example.invalid","commit","-qm","fixture")


def prepare(mod):
    git("init","-q")
    for name in mod["rename"]:
        item = Path(name)
        item.parent.mkdir(exist_ok=True,parents=True)
        item.write_bytes(b"test")
    Path(mod["rust"]+"lib.rs").write_text("mod con;")
    for i in range(3072):
        item = Path(f"lib/p{i//8:03}/x{i%8}.rt")
        item.parent.mkdir(exist_ok=True,parents=True)
        item.write_text(str(i))
    for i in range(128):
        Path(f"dir{i:03}").symlink_to(f"lib/p{3*i:03}")
    git("add",".")
    commit()


def build(mod):
    start = perf_counter_ns()
    with redirect_stdout(io.StringIO()):
        mod["build"]("src.zip")
    elapsed = (perf_counter_ns()-start)/1e6
    info = json.loads(Path("src.zip.json").read_text())
    if (info["tracked"],len(info["aliases"]),len(info["hashes"])) != (3205,128,4101):
        raise ValueError("fixture inventory")
    with ZipFile("src.zip") as z:
        if len(z.namelist()) != len(info["hashes"]):
            raise ValueError("ZIP count")
        for name in z.namelist():
            if sha256(z.read(name)).hexdigest() != info["hashes"][name]:
                raise ValueError(name)
    Path("src.zip").unlink()
    Path("src.zip.json").unlink()
    return round(elapsed,3),info


def omission(mod):
    with redirect_stdout(io.StringIO()):
        mod["build"]("omission.zip")
    with ZipFile("omission.zip") as z:
        if any(n.startswith("missing/") for n in z.namelist()):
            raise ValueError("fixture included untracked file")
    Path("omission.zip").unlink()
    Path("omission.zip.json").unlink()


def main():
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("old", type=Path, help="export.py from " + BASE)
    args = parser.parse_args()
    versions = {"old":args.old.resolve(), "new":WINDOWS/"export.py"}
    pins = {key:sha256(p.read_bytes()).hexdigest() for key,p in versions.items()}
    if pins["old"] != OLD:
        raise ValueError("baseline")
    modules = {key:runpy.run_path(str(p)) for key,p in versions.items()}
    samples = {key:[] for key in versions}
    reference = None
    with TemporaryDirectory() as tmp, chdir(tmp):
        prepare(modules["old"])
        for i in range(6):
            for key in (("old","new") if i%2==0 else ("new","old")):
                ms,info = build(modules[key])
                if reference is None:
                    reference = info
                if info != reference:
                    raise ValueError("changed manifest")
                samples[key].append(ms)
        Path("untracked").mkdir()
        Path("untracked/only").write_text("not in Git")
        Path("missing").symlink_to("untracked")
        git("add","missing")
        commit()
        omission(modules["old"])
        try:
            omission(modules["new"])
        except ValueError as error:
            if str(error) != "directory alias without tracked members: missing":
                raise
        else:
            raise ValueError("accepted missing target")
    med = {key:round(median(values),3) for key,values in samples.items()}
    print(json.dumps(dict(original=BASE, python=sys.version.split()[0], platform=sys.platform,
        metric="wall milliseconds for build including Git and ZIP, excluding post-build checks",
        tracked=3205, aliases=128, exported=4101, identicalManifests=12,
        untrackedTarget={"old":"silently omitted","new":"rejected"},
        sha256=pins, samples=samples, medians=med, ratio=round(med["old"]/med["new"],2)),indent=2))


if __name__ == "__main__":
    main()
