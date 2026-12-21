phase=capture-genuine-packed-formatter-and-printer
dump() { $RUN_UNDER "$stage/wasmreader" "$1" "$stage/$2.mir" "$3" >"$receipt/$4.txt"; }
dump decl std 'std::fmt::formatter::Options' Options
dump decl std 'std::fmt::formatter::Formatter' Formatter
dump decl std 'std::fmt::printing::Printer' Printer
dump decl std 'std::fmt::packed::Count' Count
dump decl std 'std::fmt::packed::Placing' Placing
dump decl std 'std::fmt::printing::impl-Write-for-Printer' Printer-Write-impl
dump decl std 'std::fmt::numbers::impl-Display-for-u32' u32-Display-impl
dump entry std 'std::fmt::formatter::impl-Options::new' options-new
dump entry std 'std::fmt::formatter::impl-Formatter-a-W::new' formatter-new
dump entry std 'std::fmt::formatter::impl-Formatter-a-W::is_plain' formatter-is-plain
dump entry std 'std::fmt::formatter::impl-Formatter-W::pad_integral' formatter-pad-integral
dump entry std 'std::fmt::formatter::impl-Formatter-W::write_str' formatter-write-str
dump entry std 'std::fmt::packed::impl-Count::none' count-none
dump entry std 'std::fmt::packed::impl-Count::get' count-get
dump entry std 'std::fmt::packed::impl-Placing::new' placing-new
dump entry std 'std::fmt::printing::impl-Printer::new' printer-new
dump entry std 'std::fmt::printing::impl-Printer-2::display' printer-display
dump entry std 'std::fmt::printing::impl-Printer-2::close_hole' printer-close-hole
dump entry std 'std::fmt::printing::impl-Write-for-Printer::write_str' printer-write-str
dump entry std 'std::fmt::printing::impl-Printer::finish' printer-finish
dump entry std 'std::fmt::printing::impl-Printer::pass_on' printer-pass-on
dump entry std 'std::fmt::numbers::impl-Display-for-u32::fmt_to' u32-fmt-to
dump entry std 'std::fmt::integer::show' integer-show
dump entry std 'std::fmt::integer::impl-Radix::digit_bits' radix-digit-bits
dump entry core 'core::str::from_utf8_unchecked' from-utf8-unchecked
$RUN_UNDER "$stage/wasmreader" index "$stage/std.mir" >"$receipt/std.symbols.tsv"
$RUN_UNDER "$stage/wasmreader" index "$stage/core.mir" >"$receipt/core.symbols.tsv"
$RUN_UNDER "$stage/wasmreader" entry build/capsule/scalar040.mir 'scalar040::main' >"$receipt/original040.txt"
find compiler/backend -iname '*.rt' -print0 | xargs -0 grep -nE 'pub fn statics\(|pub fn static_data\(|fn get_static\(' >"$receipt/compiler-static-accessor-headers.txt" || test "$?" -eq 123
sha256sum "$receipt"/*.txt >"$receipt/bodies.sha256"
phase=complete
