"""Replay the pinned 046 RV64 programs. Inspection is the default."""
import argparse
import hashlib
import io
import json
from pathlib import Path
import platform
import subprocess
import tempfile
import zipfile

PIN = "30f7037d1b22d2025fb6bbee3e0220be044d41e2ea217ebfcbbcc4ade3419e8e"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def require(test, message):
    if not test:
        raise ValueError(message)


def check_trial(data, model):
    lines = data.decode("ascii").splitlines()
    require(len(lines) == 4, "four rows")
    for key, line in zip(("W0R0","W0R1","W1R0","W1R1"),lines):
        name, *fields = line.split()
        require(key == name and len(fields)==4 and all(x.isdecimal() for x in fields), "shape")
        counts = list(map(int, fields))
        require(sum(counts) == 131072, "rounds")
        require(all(n==0 or f"{i//2},{i%2}" in model[key] for i,n in enumerate(counts)), "forbidden outcome")
        require(key != "W1R1" or counts[2] == 0, "stale payload")


def load(data):
    require(digest(data) == PIN, "original 046 ABI ZIP required")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        require(len(set(z.namelist())) == len(z.namelist()), "duplicate")
        files = {name:z.read(name) for name in z.namelist()}
    sums = files.pop("SHA256SUMS").decode().splitlines()
    require(len(files)==137 and sorted(sums)==sorted(digest(v)+"  ./"+k for k,v in files.items()), "inventory")
    for key in ("033","035","036"):
        elf = files[key+"/riscv64.elf"]
        require(elf[:6] == b"\x7fELF\x02\x01" and elf[18:20]==b"\xf3\x00", "ELF64 RV")
    require(files["033/expected.bin"]==files["033/riscv64.bin"], "033")
    for bits in (128,256,512):
        require(files["036/expected.bin"]==files[f"036/riscv64-{bits}.bin"], "036")
    model = json.loads(files["034/orders.json"])
    old = files["035/riscv64.txt"]
    check_trial(old,model)
    prefix = b"\n".join(old.splitlines()[:3]) + b"\n"
    for corrupted in (old.splitlines()[0], old+old, prefix+b"W1R1 0 0 1 131071",
                      prefix+b"W1R1 0 0 0 1",prefix+b"W1R1 -1 0 0 131073"):
        try:
            check_trial(corrupted,model)
        except ValueError:
            continue
        raise ValueError("accepted corrupt counts")
    return files, model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--mode", choices=("inspect","direct","qemu"), default="inspect")
    parser.add_argument("--out", type=Path, default=Path("rv-results"))
    args = parser.parse_args()
    files, model = load(args.archive.read_bytes())
    print("Pinned archive, 137 members, RV64 identities, archived outputs and 5 controls verified")
    if args.mode=="inspect":
        return
    if args.mode=="direct":
        require(platform.system()=="Linux" and platform.machine()=="riscv64", "Linux RV64 host required")
    args.out.mkdir(exist_ok=False)
    record = dict(mode=args.mode, host=platform.machine(), kernel=platform.release(), archive=PIN,
                  hardware_attested=False, inputs={}, outputs={})
    if args.mode=="qemu":
        record["emulator"] = subprocess.check_output(["qemu-riscv64","--version"],text=True).splitlines()[0]
    with tempfile.TemporaryDirectory() as tmp:
        for k in ("033","035","036"):
            path = Path(tmp)/(k+".elf")
            raw = files[k+"/riscv64.elf"]
            path.write_bytes(raw)
            path.chmod(0o700)
            record["inputs"][k] = digest(raw)
            trials = [1]
            if k=="035":
                trials = range(1,6)
            elif k=="036" and args.mode=="qemu":
                trials = [128,256,512,1024]
            for i in trials:
                cmd = []
                if args.mode=="qemu":
                    cmd = ["qemu-riscv64"]
                    if k=="036":
                        cmd += ["-cpu",f"rv64,v=true,vlen={i},elen=64,vext_spec=v1.0"]
                output = subprocess.check_output(cmd+[str(path)],timeout=90)
                name = f"{k}-{i}." + ("txt" if k=="035" else "bin")
                (args.out/name).write_bytes(output)
                if k=="035":
                    check_trial(output,model)
                else:
                    require(output==files[k+"/expected.bin"],name)
                record["outputs"][name] = digest(output)
                print(name,len(output),digest(output),flush=True)
    (args.out/"record.json").write_text(json.dumps(record,indent=2)+"\n")


if __name__=="__main__":
    main()
