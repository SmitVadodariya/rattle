#!/usr/bin/env bash
# Build only the ordinary Stage 5 core crate using the exact upstream schedule.
set -Eeuo pipefail
umask 022
export LC_ALL=C
[[ $# == 1 && -f $1 && ! -L $1 && -n $RUNNER_TEMP ]]
repo=$(git rev-parse --show-toplevel)
upstream=3237c1496bb7566637d2bacf51c67d8c984d4e56
profile=compiler/cli/rattle/profile.txt
profile_blob=33d19492cf94c11a4199ea39f040b4af940b62f2
receipt=$RUNNER_TEMP/stage5-core-receipts
install -d -m 0700 "$receipt"
phase=verify
trap 'rc=$?; printf "%s\t%d\n" "$phase" "$rc" >"$receipt/terminal.tsv"; if ((rc)); then printf "Stage 5 core failed: phase=%s status=%d\n" "$phase" "$rc" >&2; fi' EXIT
[[ $(git -C "$repo" rev-parse HEAD) == "$GITHUB_SHA" ]]
git -C "$repo" diff --no-ext-diff --exit-code "$upstream" -- antt rattle x86-model
grep -qw avx2 /proc/cpuinfo
{
  printf 'upstream\t%s\nprofile_git_blob\t%s\nfunctional_acceptance_run\t50600474425\nstage4_archive_id\t17356070789\n' "$upstream" "$profile_blob"
  free -b
  df -B1 .
} | tee "$receipt/provenance.txt"
top=$(mktemp -d /tmp/rattle-public-stage3.XXXXXXXX)
chmod 0755 "$top"
git -C "$repo" archive --format=tar "$upstream" rattle | tar -x --no-same-owner -C "$top"
[[ ! -e $top/.git && ! -e $top/rattle/.git ]]
install -d -m 0755 "$top/rattle/build" "$top/rattle/build/validated-input"
install -d -m 0777 "$top/rattle/build/stage3"
python3 "$repo/universal/tools/stage-five-anchor.py" "$1" "$top/rattle/build/validated-input" | tee "$receipt/transport.txt"
cd "$top/rattle"
[[ $(git hash-object "$profile") == "$profile_blob" ]]
sha256sum "$profile" | tee "$receipt/profile.sha256"
compiler=build/validated-input/rattle-stage4
# The previously proven compiler cage mounts only this writable directory.
compiled=build/stage3
export RUN_UNDER="bash $repo/universal/tools/stage-three-cage.sh"
check_file() { [[ -f $1 && ! -L $1 && -s $1 && $(stat -c %h "$1") == 1 ]]; }
phase=front
for kind in interface codegen-interface bodies; do
  timeout --kill-after=20s 45m /usr/bin/time -f 'elapsed_seconds=%e peak_rss_kib=%M status=%x' \
    -o "$receipt/$kind.time" \
    bash -c 'set -Eeuo pipefail; source bootstrap/steps.sh; source_step "$1" "$2" library/core "$3"' \
    _ "$compiler" "$compiled" "$kind"
  check_file "$compiled/core.$kind"
done
phase=upstream-o3
timeout --kill-after=30s 180m /usr/bin/time -f 'elapsed_seconds=%e peak_rss_kib=%M status=%x' \
  -o "$receipt/o3.time" \
  bash -c 'set -Eeuo pipefail; source bootstrap/steps.sh; optimize_crate "$1" "$2" library/core -O3 --profile "$3"' \
  _ "$compiler" "$compiled" "$profile"
check_file "$compiled/core.object"
phase=seal
install -d -m 0700 "$receipt/core-products"
for kind in interface codegen-interface bodies object; do
  check_file "$compiled/core.$kind"
  install -m 0444 "$compiled/core.$kind" "$receipt/core-products/core.$kind"
  cmp -- "$compiled/core.$kind" "$receipt/core-products/core.$kind"
done
(
  cd "$receipt"
  sha256sum core-products/core.{bodies,interface,codegen-interface,object} | tee products.sha256
  sha256sum --check products.sha256
  for t in interface codegen-interface bodies o3; do printf '%s ' "$t"; cat "$t.time"; done
)
phase=compare
# Only now restore the prior four products, outside the compiler's sandbox.
reference=$(mktemp -d "$RUNNER_TEMP/reference-core.XXXXXXXX")
python3 "$repo/universal/tools/stage-four-inputs.py" core "$RUNNER_TEMP/stage4-core-reference.zip" "$reference" >"$receipt/reference-transport.txt"
for kind in interface codegen-interface bodies object; do
  cmp -- "$receipt/core-products/core.$kind" "$reference/core.$kind"
  printf '%s\tbyte-identical\n' "$kind" | tee -a "$receipt/equality.tsv"
done
phase=complete
echo 'Stage 5 core: all four independently regenerated products equal Stage 4 byte for byte; the remainder and final recursive comparison are not tested by this gate.'
