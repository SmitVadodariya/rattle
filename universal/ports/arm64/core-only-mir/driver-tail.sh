
# Checkpoint actual named Core; separately save the bounded app parse and MIR.
test -s Crate_core
sha256sum Crate_core > "$MIR_EVIDENCE/core-named.sha256"
test "$(grep -c '^' "$manifest")" -eq 5
for c in branch import_case unresolved wrong_type; do
    test -s "Syntax100_$c" && test -s "Crate_$c"
    cp "Syntax100_$c" "$MIR_EVIDENCE/parse/$c.antt"
    # Exact begin slot is the prior crate's item count stored by name_crate.
    printf 'Crate_%s.count\n' "$c" | evaluate "Start_$c" ℕ "Crate_$c"
done
printf 'Every.count\n' | evaluate EndAll ℕ Every
cases=(branch import_case unresolved wrong_type)
for i in 0 1 2 3; do
    c=${cases[i]}
    start=$(cat "Start_$c")
    if [ "$i" -eq 3 ]; then end=$(cat EndAll); else end=$(cat "Start_${cases[i+1]}"); fi
    [[ "$start" =~ ^[0-9]+$ && "$end" =~ ^[0-9]+$ ]]
    (( start > 0 && end > start && end - start < 30 ))
    printf '%s %s %s\n' "$c" "$start" "$end" >> "$MIR_EVIDENCE/ranges.txt"
    printf 'translate_batch Every %s %s\n' "$start" "$end" | evaluate "Mir_$c" Translated Every
    cp "Mir_$c" "$MIR_EVIDENCE/mir/$c.antt"
done
