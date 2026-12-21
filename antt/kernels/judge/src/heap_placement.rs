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
    top: usize, first: usize, header: u64, mut put: impl FnMut(usize, u64),
) {
    let header_at = first - 1;
    (top..header_at).for_each(|cell| put(cell, 0));
    put(header_at, header);
}
