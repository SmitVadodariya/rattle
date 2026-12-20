#!/usr/bin/env bash
set -Eeuo pipefail
umask 022
export LC_ALL=C
repo=$(git rev-parse --show-toplevel)
receipt=$RUNNER_TEMP/stage5-layout-context
install -d -m 0700 "$receipt"
phase=pin
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; printf "K1 phase=%s status=%d\n" "$phase" "$rc"' EXIT
[[ $(uname -sm) == 'Linux x86_64' && $(git rev-parse HEAD) == "$GITHUB_SHA" ]]
git diff --no-ext-diff --exit-code 3237c1496bb7566637d2bacf51c67d8c984d4e56 -- antt rattle x86-model
# The native executable and all 837 fixed-point product identities remain
# exactly the previous accepted Stage5 archive. No native compiler is rebuilt.
d=$(mktemp -d "$RUNNER_TEMP/stage5-native-seal.XXXXXXXX")
python3 "$repo/universal/tools/stage-five-scalar040-inputs.py" binary "$RUNNER_TEMP/stage5-accepted.zip" "$d"
sha256sum "$d/"{rattle-stage5,product-tree.sha256} >"$receipt/stage5-native-pins.sha256"
cp "$d/product-tree.sha256" "$receipt/native-fixed-point-837.sha256"
python3 - "$RUNNER_TEMP/j1-source.zip" "$receipt" <<'PY'
import hashlib,sys,zipfile
from pathlib import Path
p,o=map(Path,sys.argv[1:])
assert p.stat().st_size==71721 and hashlib.sha256(p.read_bytes()).hexdigest()=="5c58e378e5f5d5cafcb0a6993692cd94fe96d79a1e2b389cde815e58b64d79c8"
with zipfile.ZipFile(p) as z:
 assert z.read("terminal.tsv")==b"complete\t0\n" and len(z.namelist())==len(set(z.namelist()))
 data=z.read("original040-x64-layout.tsv")
 assert hashlib.sha256(data).hexdigest()=="45eae0699f09958c82528aa9d088e83f219d8804757e8e0c1206b8ffae3d3203"
 (o/"original040-x64-layout.tsv").write_bytes(data)
PY
phase=independent-x64-and-wasm
src="$repo/universal/tools/stage-five-layout-context-witness.c"
clang --version | tee "$receipt/clang-version.txt"
clang -Wall -Werror -O2 "$src" -o "$d/witness-x64"
"$d/witness-x64" | tee "$receipt/native-clang.json"
clang --target=wasm32-unknown-unknown -Wall -Werror -O2 -nostdlib -fuse-ld=lld \
  -Wl,--no-entry -Wl,--strip-all \
  -Wl,--export=usize -Wl,--export=usize_align -Wl,--export=pointer -Wl,--export=pointer_align \
  -Wl,--export=array7 -Wl,--export=array7_align "$src" -o "$receipt/wasm32-clang.wasm"
node "$repo/universal/tools/stage-five-layout-context-wasm.cjs" "$receipt/wasm32-clang.wasm" | tee "$receipt/wasm32-clang.json"
phase=namespace-and-cache
PYTHONDONTWRITEBYTECODE=1 PYTHONPATH="$repo/universal/tools" python3 "$repo/universal/tools/stage-five-layout-context-test.py" "$receipt"
cmp "$receipt/default-native-replay.tsv" "$receipt/original040-x64-layout.tsv"
sha256sum "$receipt/"{default-native-replay.tsv,wasm32-clang.wasm,native-clang.json,wasm32-clang.json,verified-layout-context.json} | tee "$receipt/verified-sha256.txt"
echo 'K1: eight original native layout rows byte-exact, admitted Wasm32 geometry independently executed, cache target identity enforced.'
phase=complete
