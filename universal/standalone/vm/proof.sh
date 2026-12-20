#!/usr/bin/env bash
# Inside a fresh disposable guest only. No remote provisioning or workflow calls.
set -euo pipefail
umask 077
export LC_ALL=C
here=$(cd "$(dirname "$0")" && pwd)
root=$HOME/rattle-vm
src=$root/source
proof=$root/results
revision=3237c1496bb7566637d2bacf51c67d8c984d4e56
compiler=f33002fbf311d44a0c1d4df229dbcbed5bdb06e401a992fb12f615fdc35747e0
case "${1:-}" in
  preflight) exec python3 "$here/preflight.py" start ;;
  start|resume|tests) ;;
  *) echo 'usage: bash proof.sh preflight|start|resume|tests' >&2; exit 2 ;;
esac
cd "$HOME"
if [[ $1 == start ]]; then
  python3 "$here/preflight.py" start
  mkdir "$root"
else
  python3 "$here/preflight.py" final
  test -d "$root"
fi
mkdir -p "$proof" "$root/bin"
exec 9>"$root/lock"
flock -n 9 || exit 3
# Keep descriptor 9 out of persistent Bazel servers.
exec > >(tee -a "$proof/session.log" 9>&-) 2>&1
export PATH="$root/bin:$HOME/.cargo/bin:/usr/local/bin:/usr/bin:/bin"
unset ANTT ANTT_CORE BIN WORK MIR LISTING MAX_TYPE_DEPTH BAZELISK_BASE_URL USE_BAZEL_VERSION
export JOBS=4 THREADS=1 KERNEL=both RUN_UNDER=
if [[ ! -f $root/bin/bazel ]]; then
  curl -fsSL https://github.com/bazelbuild/bazelisk/releases/download/v1.31.0/bazelisk-linux-amd64 -o "$root/bin/download"
  echo "37c6c243a5a0d2cb6a16a74012c108c47ae9eb5c0455251881e66e7f393a4ce1  $root/bin/download" | sha256sum -c -
  install -m755 "$root/bin/download" "$root/bin/bazel"
fi
echo "37c6c243a5a0d2cb6a16a74012c108c47ae9eb5c0455251881e66e7f393a4ce1  $root/bin/bazel" | sha256sum -c -
if [[ ! -d $src/.git ]]; then
  git init -q "$src"
fi
if ! git -C "$src" rev-parse --verify HEAD >/dev/null 2>&1; then
  git -C "$src" fetch --depth=1 https://github.com/SmitVadodariya/rattle.git "$revision"
  git -C "$src" checkout -q --detach "$revision"
fi
test "$(git -C "$src" rev-parse HEAD)" = "$revision"
git -C "$src" diff --exit-code HEAD -- .
cd "$src/rattle"
echo 'ea9e1a8a5917ee57cc99303ef5791de90db65f76b24df0cc39ddb3e10fdce83f  bootstrap/recheck/recheck.sh
5d091a3465f116947e697deceb04e50e0af1a07aa442c04bfdf79a3ce7d88c02  bootstrap/recheck/caches.sh' | sha256sum -c -
phase() {
  local name=$1
  shift
  date -u
  echo "Starting $name"
  /usr/bin/time -v -o "$proof/$name.time" "$@" 9>&- >"$proof/$name.log" 2>&1 ||
    { tail -40 "$proof/$name.log" >&2; return 1; }
}
if [[ ! -f $proof/bootstrap.sha256 ]]; then
  (cd ../antt && rustup toolchain install nightly-2026-08-15 --profile minimal --target x86_64-unknown-linux-musl && rustup target add x86_64-unknown-linux-musl)
  if [[ -f $HOME/17356074679.zip ]]; then
    echo "296aadda92b9371d75bcb51f642f4d8d1b000f59680c35b117fb8852aeb4c497  $HOME/17356074679.zip" | sha256sum -c -
    mkdir -p build
    unzip -p "$HOME/17356074679.zip" rattle-stage5 >build/rattle
    echo "$compiler  build/rattle" | sha256sum -c -
    chmod 755 build/rattle
    phase tools bash -euc 'source bootstrap/steps.sh; export ANTT_CACHE_DIR=$PWD/build/antt-gen; mkdir -p "$ANTT_CACHE_DIR"; build_antt; generate_sources; bootstrap/mounts/generate.sh'
  else
    phase bootstrap ./bootstrap.sh
  fi
  sha256sum build/rattle build/cargo/release/antt >"$proof/bootstrap.sha256.tmp"
  mv "$proof/bootstrap.sha256.tmp" "$proof/bootstrap.sha256"
fi
sha256sum -c "$proof/bootstrap.sha256"
if [[ $1 == tests ]]; then
  exec bash "$here/tests.sh" "$proof"
fi
if [[ -f $proof/accepted.sha256 ]]; then
  sha256sum -c "$proof/accepted.sha256"
  sha256sum --quiet -c "$proof/inputs.sha256"
  exit 0
fi
seal() {
  sha256sum build/listing build/verified.mir "$proof/caches"
  while IFS= read -r cache; do
    test -d "$cache"
    test -z "$(find "$cache" ! -type f ! -type d -print -quit)"
    find "$cache" -type f -print0 | sort -z | xargs -0 -r sha256sum
  done <"$proof/caches"
}
if [[ ! -f $proof/inputs.sha256 ]]; then
  phase verdict bazel --batch build --jobs=2 --define checked=off //compiler/cli/verified
  bootstrap/recheck/caches.sh compiler/cli/verified >"$proof/caches"
  grep -q '/compiler/cli/verified/verified.verdict.cache$' <(tail -1 "$proof/caches")
  if [[ ! -f $proof/listing.sha256 ]]; then
    phase listing bootstrap/recheck/listing.sh build/listing
    sha256sum build/listing >"$proof/listing.sha256"
  fi
  sha256sum -c "$proof/listing.sha256"
  bootstrap/recheck/mir.sh build/listing compiler/cli/verified >build/verified.mir.tmp
  test -s build/verified.mir.tmp
  mv build/verified.mir.tmp build/verified.mir
  seal >"$proof/inputs.sha256.tmp"
  mv "$proof/inputs.sha256.tmp" "$proof/inputs.sha256"
fi
seal | cmp - "$proof/inputs.sha256"
mapfile -t chain <"$proof/caches"
python3 "$here/preflight.py" final
export WORK MIR=$PWD/build/verified.mir LISTING=$PWD/build/listing
WORK=$(mktemp -d "$proof/check.XXXXXXXX")
phase recheck bootstrap/recheck/recheck.sh verified "$WORK/verified" "${chain[@]}"
test -s "$WORK/cut.mir"
test -s "$WORK/verified"
test -x "$WORK/verified"
test -s "$WORK/claim.listing"
test "$(grep -c '^-- it rests on .*; axioms: none$' "$WORK/final.listing")" -eq 2
seal | cmp - "$proof/inputs.sha256"
sha256sum "$WORK"/{verified,cut.mir,claim.listing,final.listing} "$proof/inputs.sha256" >"$proof/accepted.sha256.tmp"
mv "$proof/accepted.sha256.tmp" "$proof/accepted.sha256"
echo "Dual-kernel recheck and assembly completed: $WORK"
