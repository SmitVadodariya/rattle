// SPDX-License-Identifier: Apache-2.0
use super::*;
include!("real_fixture.rs");
#[test]
fn pinned_original_table_grow_exact_numeric_slots(){
    let objects=physical_fixture();
    let cells=Cells::new(1<<12).unwrap();
    let mut t=Table{rows:cells.room(),bits:10,taken:0,most:10};
    let h=|x:&[u64]|mix(limbs_mixed(x,|x|*x),Header::new(Kind::Big,x.len(),0).0);
    let row=|i:usize,w:&[u64]| h(w)&HASH | (2 + i*6) as u64;
    t.add(objects.iter().take(511).enumerate().map(|(i,w)|row(i,w)));
    let pending_hash=h(&objects[511]);
    let pending_slot=t.places(pending_hash).find(|&slot|t.rows.at(slot).get()==0).unwrap();
    t.put(pending_slot,pending_hash,2+511*6);
    assert_eq!(t.taken,512);
    assert!(t.full());
    t.grow();
    assert_eq!((t.bits,t.taken),(12,512));
    let raw=t.rows.all()[..1<<12].iter().flat_map(|c|c.get().to_le_bytes()).collect::<Vec<_>>();
    std::fs::write(std::env::var_os("LINUX_MIGRATION_OUTPUT").unwrap(),raw).unwrap();
    println!("pinned_actual_linux_hot_growth rows=512 old_bits=10 grown_bits=12 original_table_grow=true");
}
