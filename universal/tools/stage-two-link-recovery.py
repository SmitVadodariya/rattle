#!/usr/bin/env python3
"""Relink Stage 2 from two exact public artifacts, without recompiling crates."""
import hashlib
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import zipfile

sys.dont_write_bytecode = True
PRODUCER_RUN = "50542433075"
PRODUCER_COMMIT = "c2d436882c6d2dfc38c480c3b7929ef03f7c8284"
STAGE1_ZIP = "66d055ee38e42732e5445887a08f53bea3c25ae77ebf3b120723fbe7da04c0c5"
SLICE4_ZIP = "ca5f8efd6d8e2b1a0572f1dfef86352535b89d61369cb74f4f4204e1d52c47ab"
TOOLS = Path("universal/tools")

def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def require(ok, why):
    if not ok:
        raise ValueError(why)

def check_outer(path, expected):
    require(path.is_file() and not path.is_symlink() and 0 < path.stat().st_size <= 128*1024**2,
            "invalid GitHub transport file")
    require(sha(path) == expected, "GitHub artifact digest disagrees with pinned producer: " + path.name)
    print(f"Verified complete transport: {path.name} SHA-256 {expected}")

def trusted_source():
    subprocess.run(["git", "diff", "--exit-code", PRODUCER_COMMIT, "--",
                    "rattle", "antt", "x86-model",
                    str(TOOLS / "stage-two-checkpoint.sh"),
                    str(TOOLS / "stage-two-checkpoint.py"),
                    str(TOOLS / "stage-two-cage.sh")], check=True)

def unpack_slice(outer, inner):
    with zipfile.ZipFile(outer) as z:
        require(z.namelist() == ["slice-4.zip"], "unexpected prior compiler-slice transport layout")
        info = z.getinfo("slice-4.zip")
        require(0 < info.file_size <= 128*1024**2, "unexpected compiler-slice transport size")
        with z.open(info) as f, inner.open("xb") as out:
            shutil.copyfileobj(f, out, 1024*1024)

OLD = '''set +e
(ulimit -f 2048; timeout 45s $RUN_UNDER "$stage2/rattle") \\
   > "$RUNNER_TEMP/stage2-cmd.stdout" 2> "$RUNNER_TEMP/stage2-cmd.stderr"
rc=$?
set -e
test "$rc" = 1
test ! -s "$RUNNER_TEMP/stage2-cmd.stdout"
grep -Fx 'usage: rattle STEP --crate-name NAME --output FILE [OPTION]... INPUT...' "$RUNNER_TEMP/stage2-cmd.stderr"
'''
NEW = '''candidate=$RUNNER_TEMP/stage2-link-candidate
install -d -m 0755 "$candidate"
install -m 0444 "$stage2/rattle" "$candidate/rattle-stage2.elf.unvalidated"
install -m 0444 "$image" "$candidate/antt-musl-image.elf.unvalidated"
(cd "$candidate" && sha256sum *.unvalidated > linked-unvalidated-sha256.txt)
echo 'Saved a linked candidate. It is not eligible for Stage 3 until smoke passes.'

smoke_stdout=$RUNNER_TEMP/stage2-cmd.stdout
smoke_stderr=$RUNNER_TEMP/stage2-cmd.stderr
if (ulimit -f 2048; timeout 45s $RUN_UNDER "$stage2/rattle") > "$smoke_stdout" 2> "$smoke_stderr"; then
  rc=0
else
  rc=$?
fi
printf 'Stage 2 CLI smoke: status=%s stdout_bytes=%s stderr_bytes=%s\\n' \\
  "$rc" "$(wc -c < "$smoke_stdout")" "$(wc -c < "$smoke_stderr")"
if [[ $rc != 1 ]] || [[ -s $smoke_stdout ]] ||
   ! grep -Fx 'usage: rattle STEP --crate-name NAME --output FILE [OPTION]... INPUT...' "$smoke_stderr"; then
  python3 -c 'import sys; from pathlib import Path
for s in sys.argv[1:]:
    with Path(s).open("rb") as f:
        print(Path(s).name + " first 512 bytes: " + ascii(f.read(512)))' "$smoke_stdout" "$smoke_stderr"
  echo 'Stage 2 CLI acceptance failed; candidate remains unvalidated.' >&2
  exit 1
fi
'''
RESTORE = 'python3 "$tool" restore "$stage2" "$transport/$incoming.zip" "$incoming" "$PRECEDING_DIGEST" "$' + '{prior_files[@]}"'
# Only the transport receipt uses the exact old identity. Compiler/source
# checkout checks and every later command run with the current identity.
def derive(original):
    target = RESTORE
    require(original.count(OLD) == 1 and original.count(target) == 1, "pinned linker seams changed")
    return original.replace(OLD, NEW).replace(
        target, f'env GITHUB_RUN_ID={PRODUCER_RUN} GITHUB_SHA={PRODUCER_COMMIT} ' + target)

def execute():
    trusted_source()
    temp = Path(os.environ["RUNNER_TEMP"])
    stage1 = temp / "verified-stage1.outer.zip"
    slice4 = temp / "verified-slice4.outer.zip"
    check_outer(stage1, STAGE1_ZIP)
    check_outer(slice4, SLICE4_ZIP)
    spec = importlib.util.spec_from_file_location("checked_transport", TOOLS / "stage-two-checkpoint.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.unpack_previous(stage1, Path("rattle/build"))
    transport = temp / "stage2-transfer"
    transport.mkdir(exist_ok=True)
    inner = transport / "slice-4.zip"
    unpack_slice(slice4, inner)
    child = derive((TOOLS / "stage-two-checkpoint.sh").read_text())
    subprocess.run(["bash", "-n"], input=child, text=True, check=True)
    script = temp / "stage-two-link-verified.sh"
    with script.open("x") as out:
        out.write(child)
    print("Relinking only with exact Stage 1 and 629 dependency products, no compiler crates rerun.", flush=True)
    os.execve("/bin/bash", ["bash", str(script), "link"], dict(os.environ, PRECEDING_DIGEST=sha(inner)))

if __name__ == "__main__":
    execute()
 + '{prior_files[@]}"'
# Only the transport receipt uses the exact old identity. Compiler/source
# checkout checks and every later command run with the current identity.
def derive(original):
    target = RESTORE.replace("\\{", "{")
    require(original.count(OLD) == 1 and original.count(target) == 1, "pinned linker seams changed")
    return original.replace(OLD, NEW).replace(
        target, f'env GITHUB_RUN_ID={PRODUCER_RUN} GITHUB_SHA={PRODUCER_COMMIT} ' + target)

def execute():
    trusted_source()
    temp = Path(os.environ["RUNNER_TEMP"])
    stage1 = temp / "verified-stage1.outer.zip"
    slice4 = temp / "verified-slice4.outer.zip"
    check_outer(stage1, STAGE1_ZIP)
    check_outer(slice4, SLICE4_ZIP)
    spec = importlib.util.spec_from_file_location("checked_transport", TOOLS / "stage-two-checkpoint.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.unpack_previous(stage1, Path("rattle/build"))
    transport = temp / "stage2-transfer"
    transport.mkdir(exist_ok=True)
    inner = transport / "slice-4.zip"
    unpack_slice(slice4, inner)
    child = derive((TOOLS / "stage-two-checkpoint.sh").read_text())
    subprocess.run(["bash", "-n"], input=child, text=True, check=True)
    script = temp / "stage-two-link-verified.sh"
    with script.open("x") as out:
        out.write(child)
    print("Relinking only with exact Stage 1 and 629 dependency products, no compiler crates rerun.", flush=True)
    os.execve("/bin/bash", ["bash", str(script), "link"], dict(os.environ, PRECEDING_DIGEST=sha(inner)))

if __name__ == "__main__":
    execute()
