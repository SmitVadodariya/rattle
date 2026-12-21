
phase=same-emission-transitive-link-inputs
python3 "$K30/instrument.py" "$K30"
declare -A changed=()
affected=()
for pkg in "${list[@]}"; do
 n=$(name "$pkg")
 [[ "${unique[$n]:-}" ]] || continue
 rebuild=0
 if [[ "$n" = lower || "$n" = driver ]]; then rebuild=1; fi
 for dep in $(dependencies "$pkg"); do
  dn=$(name "$dep")
  if [[ "${changed[$dn]:-}" ]]; then rebuild=1; fi
 done
 if (( rebuild )); then changed[$n]=1; affected+=("$pkg"); fi
done
[[ "${changed[lower]:-}" && "${changed[driver]:-}" && "${changed[cli]:-}" ]]
printf '%s\n' "${affected[@]}" | tee "$receipt/rebuilt-crates.txt"
# Respect link-time compiler dependency identity checks. Rebuild the reverse
# closure against its fresh interfaces, retaining every untouched package,
# and keep originals sealed as the independent witness. Never bypass the
# version check or relabel old objects.
for pkg in "${affected[@]}"; do
 for dep in $(dependencies "$pkg"); do
  n=$(name "$dep")
  for kind in interface codegen-interface; do
   if [[ ! -e "$stage/$n.$kind" ]]; then
    test -z "${changed[$n]:-}"
    install -m 0444 "$bodies/$n.$kind" "$stage/$n.$kind"
   fi
  done
 done
 n=$(name "$pkg")
 for kind in interface codegen-interface object; do
   target="$stage/$n.$kind"
   if [[ -e "$target" ]]; then check_file "$target"; rm -- "$target"; fi
 done
 jobs=()
 for kind in interface codegen-interface object; do
  (
   if ! source_step "$compiler" "$stage" "$pkg" "$kind" >"$receipt/instrumented-$n-$kind.stdout" 2>"$receipt/instrumented-$n-$kind.stderr"; then
     cat "$receipt/instrumented-$n-$kind.stderr" >&2; exit 1
   fi
  ) &
  jobs+=($!)
 done
 failed=0
 for job in "${jobs[@]}"; do wait "$job" || failed=1; done
 test "$failed" = 0
 for kind in interface codegen-interface object; do
  check_file "$stage/$n.$kind"
 done
 sha256sum "$stage/$n.object" >> "$receipt/instrumented.sha256"
 install -m 0444 "$stage/$n.object" "build/capsule/$n.patched.object"
done
for i in "${!links[@]}"; do
 f="${links[i]##*/}"; n="${f%.object}"
 if [[ "${changed[$n]:-}" ]]; then links[i]="build/capsule/$n.patched.object"; fi
done
options=()
for dep in "${direct[@]}"; do
 n=$(name "$dep")
 at=build/capsule
 if [[ "${changed[$n]:-}" ]]; then at=$stage; fi
 options+=(--interface "$at/$n.interface" --codegen-interface "$at/$n.codegen-interface")
done
