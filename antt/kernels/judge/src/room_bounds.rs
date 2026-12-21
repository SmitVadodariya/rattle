// SPDX-License-Identifier: Apache-2.0
//! Address-independent bounds for arena cells. This does not make memory accessible.
use std::ops::Range;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum CellBounds {
    Reversed,
    End,
}

#[inline(always)]
pub(crate) fn cell_range(
    capacity: usize,
    range: Range<usize>,
) -> Result<Range<usize>, CellBounds> {
    if range.start > range.end {
        Err(CellBounds::Reversed)
    } else if range.end > capacity {
        Err(CellBounds::End)
    } else {
        Ok(range)
    }
}

#[inline(always)]
pub(crate) fn extent_end(first: usize, count: usize) -> Option<usize> {
    first.checked_add(count)
}
