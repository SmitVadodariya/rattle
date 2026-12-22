// SPDX-License-Identifier: Apache-2.0
//! The existing Judge lookup policy without an assumption about how a row is backed.
use crate::value::PLACE;
const PATIENCE: usize = 256;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub(crate) enum Tier {
    Near,
    Hot,
    Far,
}

#[inline(always)]
pub(crate) fn listed(h: u64) -> u64 {
    1 << (u64::from(PLACE) + (h >> 28 & 255) * 12 / 256)
}

#[inline(always)]
pub(crate) fn table_places(bits: u32, h: u64) -> impl Iterator<Item = usize> {
    let (first, last) = ((h >> (64 - bits)) as usize, (1 << bits) - 1);
    (first..first + PATIENCE).map(move |row| row & last)
}

#[inline(always)]
pub(crate) fn find_in_table<T, E>(
    bits: u32,
    h: u64,
    mut read: impl FnMut(usize) -> Result<u64, E>,
    mut check: impl FnMut(usize, u64) -> Result<Option<T>, E>,
) -> Result<Result<T, usize>, E> {
    for slot in table_places(bits, h) {
        let row = read(slot)?;
        if row == 0 {
            return Ok(Err(slot));
        }
        if let Some(known) = check(slot, row)? {
            return Ok(Ok(known));
        }
    }
    Ok(Err(1 << bits))
}

pub(crate) struct Route<T> {
    pub(crate) result: Result<T, usize>,
    pub(crate) promote_hot: Option<usize>,
}

/// Original Machine ordering: near only for new/unlisted rows, else hot,
/// near, far. A far hit requests promotion into the original hot vacancy.
/// When all miss, return the near vacancy, not the last table's vacancy.
#[inline(always)]
pub(crate) fn route_tables<T, E>(
    first: u64,
    youngest: usize,
    born: usize,
    h: u64,
    mut find: impl FnMut(Tier) -> Result<Result<T, usize>, E>,
) -> Result<Route<T>, E> {
    let only = |result| Route {
        result,
        promote_hot: None,
    };
    if youngest >= born || first & listed(h) == 0 {
        return find(Tier::Near).map(only);
    }
    let hot_slot = match find(Tier::Hot)? {
        Ok(known) => return Ok(only(Ok(known))),
        Err(row) => row,
    };
    let near_slot = match find(Tier::Near)? {
        Ok(known) => return Ok(only(Ok(known))),
        Err(row) => row,
    };
    match find(Tier::Far)? {
        Ok(known) => Ok(Route {
            result: Ok(known),
            promote_hot: Some(hot_slot),
        }),
        Err(_) => Ok(only(Err(near_slot))),
    }
}

#[inline(always)]
pub(crate) fn grown_table_bits(bits: u32) -> u32 {
    bits + if bits < 16 { 2 } else { 1 }
}

#[inline(always)]
pub(crate) fn rehash_vacancy<E>(
    bits: u32,
    h: u64,
    mut is_free: impl FnMut(usize) -> Result<bool, E>,
) -> Result<usize, E> {
    for slot in table_places(bits, h) {
        if is_free(slot)? {
            return Ok(slot);
        }
    }
    Ok(1 << bits)
}
