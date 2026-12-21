#!/usr/bin/env bash
set -euo pipefail
export LC_ALL=C
arch=$1
[[ "$(uname -sm)" == "Linux $arch" ]]
case "$arch" in
    aarch64) cli_sha=1cb0a4e3e0365368f959aa91d04960d681e8d0af9c2f1d8e647ab5b5bd9d2267; machine=AArch64;;
    x86_64) cli_sha=05cf78610df3c62c4d823236be1feb5e3daf8fb5f3d091710eafca3ab922d9c1; machine=X86-64;;
    *) exit 2;;
esac
root=$(git rev-parse --show-toplevel)
here="$root/universal/ports/arm64/core-mir-semantics"
out="$root/core-mir-semantics-evidence"
mkdir -p "$out/portable"
trap 'printf "%s\n" "$?" >"$out/exit.status"' EXIT
tool="$root/verified-host/antt"
{ uname -smr; git rev-parse HEAD; } > "$out/host.txt"
printf '%s  %s\n' "$cli_sha" "$tool" | sha256sum -c -
readelf -h "$tool" > "$out/elf.txt"
grep -Eq "Machine:.*$machine" "$out/elf.txt"
printf '%s\n' "$cli_sha" > "$out/host-cli.sha256"
chmod u+x "$tool"
cd "$root/rattle"
probe=reference/src/NativeExactCoreMirExecution.antt
test ! -e "$probe"
case "${SEMANTIC_DRIVER:-whole-tree}" in
    whole-tree) template="$here/runner.antt";;
    structured) template="$here/flat-runner.antt";;
    *) exit 2;;
esac
python3 "$here/prepare.py" "$root/universal/evidence/arm64-core-mir-recovery/core-mir-$arch.zip" "$template" "$out/portable" "$probe"
printf '\npub mod NativeExactCoreMirExecution\n' >> reference/src/Lib.antt
sha256sum "$probe" | sed "s|$probe|NativeExactCoreMirExecution.antt|" >"$out/portable/harness.sha256"
cp "$here/expected.tsv" "$out/portable/expected.tsv"
export ANTT_CACHE_DIR="$RUNNER_TEMP/exact-core-semantics-cache"
mkdir -p "$out/cases"
all=0
scope=${SEMANTIC_SCOPE:-all}
case "$scope" in
    branch-only) cases=(branch_entry choose_false choose_true); cap=255s; steps=460000000; memory=10GiB;;
    all) cases=(branch_entry import_entry choose_false choose_true pass_max absent_function zero_fuel); cap=150s; steps=240000000; memory=5GiB;;
    *) exit 2;;
esac
for item in "${cases[@]}"; do
    cmd=(timeout --kill-after=7s "$cap" "$tool" nf --whole --no-cache --step-limit "$steps" --memory-limit "$memory" "$probe" "$item")
    printf '%q ' "${cmd[@]}" >"$out/cases/$item.command"
    printf '\n' >>"$out/cases/$item.command"
    status=0
    /usr/bin/time -v -o "$out/cases/$item.time" "${cmd[@]}" >"$out/cases/$item.stdout" 2>"$out/cases/$item.stderr" || status=$?
    printf '%s\n' "$status" >"$out/cases/$item.status"
    printf '%s status=%s stdout=' "$item" "$status"
    cat "$out/cases/$item.stdout"
    if [ "$status" -ne 0 ]; then
        cat "$out/cases/$item.stderr" >&2
        all=1
    fi
done
printf '%s\n' "$all" >"$out/observations.status"
if [ "$all" -ne 0 ]; then
    timeout --kill-after=5s 1m "$tool" check --memory-limit 5GiB "$probe" >"$out/diagnostics.stdout" 2>"$out/diagnostics.stderr" || :
    cat "$out/diagnostics.stdout" "$out/diagnostics.stderr" >&2
    exit 1
fi
python3 - "$out" "${cases[@]}" <<'SEMANTIC_REPLAY'
import json
from pathlib import Path
import sys
p = Path(sys.argv[1])
order = sys.argv[2:]
original = [json.loads((p / "cases" / f"{case}.stdout").read_bytes()) for case in order]
(p / "portable" / "observations.stdout").write_text(json.dumps(";".join(original)) + "\n")
SEMANTIC_REPLAY
python3 "$here/verify.py" "$out/portable" "$scope"
