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
here="$root/universal/ports/arm64/core-mir-typecheck"
out="$root/core-mir-typecheck-evidence"
mkdir -p "$out/portable"
trap 'printf "%s\n" "$?" >"$out/exit.status"' EXIT
tool="$root/verified-host/antt"
{ uname -smr; git rev-parse HEAD; echo "$arch native host"; } > "$out/host.txt"
printf '%s  %s\n' "$cli_sha" "$tool" | sha256sum -c -
readelf -h "$tool" > "$out/elf.txt"
grep -Eq "Machine:.*$machine" "$out/elf.txt"
printf '%s\n' "$cli_sha" > "$out/host-cli.sha256"
chmod u+x "$tool"
cd "$root/rattle"
probe=reference/src/NativeExactCoreMirTypeCheck.antt
test ! -e "$probe"
python3 "$here/prepare.py" "$root/universal/evidence/arm64-core-mir-recovery/core-mir-$arch.zip" "$here/independent-headers.antt" "$out/portable" "$probe"
printf '\npub mod NativeExactCoreMirTypeCheck\n' >> reference/src/Lib.antt
sha256sum "$probe" | sed "s|$probe|NativeExactCoreMirTypeCheck.antt|" >"$out/portable/harness.sha256"
cp "$here/expected.txt" "$out/portable/expected.txt"
export ANTT_CACHE_DIR="$RUNNER_TEMP/exact-core-typecheck-cache"
cmd=(timeout --kill-after=5s 3m "$tool" nf --whole --no-cache --memory-limit 5GiB "$probe" verdict)
printf '%q ' "${cmd[@]}" >"$out/command.txt"
printf '\n' >>"$out/command.txt"
status=0
/usr/bin/time -v -o "$out/typecheck.time" "${cmd[@]}" >"$out/portable/verdict.stdout" 2>"$out/verdict.stderr" || status=$?
printf '%s\n' "$status" >"$out/verdict.status"
if [ "$status" -ne 0 ]; then
    cat "$out/verdict.stderr" >&2
    "$tool" check --memory-limit 5GiB "$probe" >"$out/diagnostics.stdout" 2>"$out/diagnostics.stderr" || :
    cat "$out/diagnostics.stdout" "$out/diagnostics.stderr" >&2
    exit "$status"
fi
cmp "$out/portable/expected.txt" "$out/portable/verdict.stdout"
