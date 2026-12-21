// SPDX-License-Identifier: Apache-2.0
fn physical_fixture() -> Vec<[u64;4]> {
    use std::collections::BTreeSet;
    let bytes=include_bytes!("fixture.bin");
    let words=bytes.chunks_exact(8).map(|a|u64::from_le_bytes(a.try_into().unwrap())).collect::<Vec<_>>();
    let mut retained=BTreeSet::new();
    let selected=words.windows(4).filter_map(|run| {
        let v:[u64;4]=run.try_into().unwrap();
        (v[3]!=0 && retained.insert(v)).then_some(v)
    }).take(512).collect::<Vec<_>>();
    assert_eq!(selected.len(),512);
    selected
}
