// SPDX-License-Identifier: Apache-2.0

//! Optional *leaf* spelling for Win32 DOS device basenames. The dot after the
//! marker cannot occur in an ordinary AnTT module's physical leaf. Never use
//! this encoding for a directory or for any non-reserved logical name.
const MARKER: &str = "__antt_win__.";

fn device_leaf(s: &str) -> bool {
    let trimmed = s.trim_end_matches(' ');
    if ["CON", "PRN", "AUX", "NUL"]
        .iter()
        .any(|x| trimmed.eq_ignore_ascii_case(x))
    {
        return true;
    }
    let Some((prefix, rest)) = trimmed.split_at_checked(3) else {
        return false;
    };
    if !(prefix.eq_ignore_ascii_case("COM") || prefix.eq_ignore_ascii_case("LPT")) {
        return false;
    }
    matches!(
        rest,
        "1" | "2" | "3" | "4" | "5" | "6" | "7" | "8" | "9" | "¹" | "²" | "³"
    )
}

pub(crate) fn escaped_file(logical: &str) -> Option<String> {
    device_leaf(logical).then(|| format!("{MARKER}{logical}.antt"))
}

pub(crate) fn logical_stem(physical_stem: &str) -> Option<&str> {
    physical_stem
        .strip_prefix(MARKER)
        .filter(|s| device_leaf(s))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn win32_leaf_round_trip_is_case_preserving_and_disjoint() {
        for s in [
            "Con", "con", "CON", "PRN", "AuX", "NUL", "COM1", "com9", "Lpt2", "COM¹", "lpt³",
        ] {
            let safe = escaped_file(s).unwrap();
            assert_eq!(logical_stem(safe.strip_suffix(".antt").unwrap()), Some(s));
            assert!(!device_leaf(safe.split('.').next().unwrap()));
        }
        for s in [
            "Connect", "CON.txt", "COM0", "COM10", "CON¹", "LPT:", "AUX/../x", "", "ordinary",
        ] {
            assert!(escaped_file(s).is_none());
            assert!(logical_stem(&format!("{MARKER}{s}")).is_none());
        }
        assert_eq!(logical_stem("Con"), None);
        assert_eq!(logical_stem("__antt_win__.Con.extra"), None);
    }
}
