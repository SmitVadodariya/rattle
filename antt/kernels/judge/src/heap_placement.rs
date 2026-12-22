// SPDX-License-Identifier: Apache-2.0
//! Numeric layout and final metadata stores for fresh heap values.
//! These helpers do not check commitment or publish an ownership capability.

#[inline(always)]
pub(crate) fn wide_limb_start(top: usize) -> Option<usize> {
    top.checked_add(2)
}

#[inline(always)]
pub(crate) fn used_limb_count(
    mut limbs: impl DoubleEndedIterator<Item = u64> + ExactSizeIterator,
) -> usize {
    limbs.rposition(|word| word != 0).map_or(0, |i| i + 1)
}

#[inline(always)]
pub(crate) fn finish_fresh_metadata(
    top: usize,
    first: usize,
    header: u64,
    mut put: impl FnMut(usize, u64),
) {
    let header_at = first - 1;
    (top..header_at).for_each(|cell| put(cell, 0));
    put(header_at, header);
}

#[inline(always)]
pub(crate) fn mix(h: u64, w: u64) -> u64 {
    (h.rotate_left(23) ^ w).wrapping_mul(0x9E37_79B9_7F4A_7C15)
}

#[inline(always)]
pub(crate) fn limbs_mixed<T>(limbs: &[T], word: impl Fn(&T) -> u64) -> u64 {
    let (fours, rest) = limbs.as_chunks::<4>();
    let lanes = (fours.iter()).fold([0; 4], |h, w| [0, 1, 2, 3].map(|k| mix(h[k], word(&w[k]))));
    (lanes.into_iter().chain(rest.iter().map(word))).fold(0, mix)
}

#[inline(always)]
pub(crate) fn matching_row_hint(row: u64, told: u64, h: u64) -> bool {
    (row ^ h) & told == 0
}

#[inline(always)]
pub(crate) fn matching_parts(
    a: impl ExactSizeIterator<Item = u64>,
    b: impl ExactSizeIterator<Item = u64>,
) -> bool {
    a.len() == b.len() && a.eq(b)
}
