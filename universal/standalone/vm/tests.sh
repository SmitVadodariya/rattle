#!/usr/bin/env bash
# Invoked by proof.sh tests in the dedicated guest, after proof preparation.
set -euo pipefail
out=${1:?results folder}
test -f bootstrap/recheck/recheck.sh
fail=0
run() {
  local name=$1
  shift
  if bazel --batch test --jobs=2 --test_strategy=linux-sandbox --nocache_test_results \
      --sandbox_default_allow_network=false "$@" >"$out/$name.log" 2>&1; then
    echo "PASS $name"
  else
    echo "FAILED $name"
    tail -15 "$out/$name.log"
    fail=1
  fi
}
run loopback //tests/library/net:{sockets,empty,options,threads}_test \
    //tests/programs/linux/options:options_test //tests/programs/linux/sockets:sockets_test //tests/programs/linux/tcp:tcp_test
run foreign //tests/programs/assuming:assuming{,.o3}_test
if python3 - <<'PY'
from pathlib import Path
flags = [set(s.split()) for s in Path('/proc/cpuinfo').read_text().splitlines() if s.startswith('flags')]
needed = set('avx2 avx512f avx512bw avx512cd avx512dq avx512vl avx512_vbmi2 avx512_vnni avx512_vpopcntdq'.split())
raise SystemExit(0 if flags and all(needed<=s for s in flags) else 1)
PY
then
  run processor //tests/programs/assembly/avx512:avx512_test \
    //tests/programs/assembly/avx512_copies:avx512_copies_test \
    //tests/programs/assembly/avx512_instructions:avx512_instructions_test \
    //tests/programs/assembly/floats:floats_test
else
  echo 'SKIP processor: guest CPU flags incomplete'
  fail=1
fi
run upstream --define checked=off //...
run compiler //compiler:proved //compiler:verdicts
exit "$fail"
