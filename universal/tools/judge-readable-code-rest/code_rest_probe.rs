// SPDX-License-Identifier: Apache-2.0
//! Real pinned Linux code lowering and original Machine rest; a test module.
use super::*;
use crate::globals::Globals;
use crate::machine::Memory;
use crate::term::{Binder,Pen};
use std::cell::{Cell,RefCell};

thread_local! {
    static ON:Cell<bool> = const { Cell::new(false) };
    static PHASES:RefCell<Vec<[u64;5]>> = const { RefCell::new(Vec::new()) };
}

pub(crate) fn note(m: &Machine<'_>, phase: u64, code: usize, charge: usize, heap_end: usize) {
    if ON.with(Cell::get) {
        let empty=m.lowered.entries.is_empty() && m.lowered.strict.is_empty() && m.lowered.blocks.is_empty();
        PHASES.with(|v| v.borrow_mut().push([phase,code as u64,charge as u64,heap_end as u64,u64::from(empty)]));
    }
}

fn save(name:&str, words:&[u64]) {
    let folder=std::env::var_os("CODE_OUTPUT").unwrap();
    let bytes=words.iter().flat_map(|w|w.to_le_bytes()).collect::<Vec<_>>();
    std::fs::write(std::path::Path::new(&folder).join(name),bytes).unwrap();
}

#[test]
fn actual_closure_lowering_rest_reclaims_tail_and_restores_fixed() {
    let g=Globals::new(1<<20);
    let mut pen=Pen::default();
    let rules=crate::kan::start(&g,&mut pen);
    assert!(g.rules.set(rules).is_ok());
    let texts={
        let mut b=g.terms.build(&mut pen);
        (0..4096).map(|i| {
            let n=b.mk(Node::Nat((i+1) as u64));
            b.mk(Node::Lam(Binder::Term,n))
        }).collect::<Vec<_>>()
    };
    let mem=Memory::new(1<<19).unwrap();
    let mut m=Machine::new(&g,&mem);
    m.begin(1<<37,1<<24,0);
    let mut count=0;
    let mut last_slot=0;
    let mut last_term=None;
    for t in texts {
        let entry=m.entry(Entry::Closure,t.0,Lenv::NONE,1);
        assert_ne!(entry,0);
        let target=entry+3;
        assert_eq!(m.text.range(target..target+1)[0].get()>>32,0);
        let first_word=m.put_code(&[]);
        m.lower(target,0);
        // Lowering can emit constant storage before installing its target.
        let installed=(m.text.range(target..target+1)[0].get()>>32) as usize;
        let after_block=m.put_code(&[]);
        assert!((first_word..after_block).contains(&installed));
        count+=1;
        last_slot=target;
        last_term=Some(t);
        if m.put_code(&[])>=17408 { break }
    }
    let used=m.put_code(&[]);
    assert!(used>=17408 && last_slot>=16384);
    let code_room=m.text.len();
    let charge=m.charged;
    assert!(charge>0);
    let key=Machine::entry_key(Entry::Closure,last_term.unwrap().0,Lenv::NONE,1);
    assert!(m.lowered.entries.get(key)>MANY);
    let raw=m.text.range(0..used);
    let before=raw.iter().map(Cell::get).collect::<Vec<_>>();
    assert_eq!(before[..FIXED.len()],FIXED);
    let selected=[1,(5..16384).find(|&i|before[i]!=0).unwrap(),
        (16384..used).find(|&i|before[i]!=0).unwrap()];
    let cells=selected.map(|i|&raw[i]);
    let addresses=cells.map(|c|std::ptr::from_ref(c).addr());
    ON.with(|flag|assert!(!flag.replace(true)));
    m.rest();
    ON.with(|flag|assert!(flag.replace(false)));
    let phases=PHASES.with(|v|std::mem::take(&mut *v.borrow_mut()));
    assert_eq!(phases.len(),4);
    assert_eq!(phases[0][0],0);
    assert_eq!(phases[0][1],used as u64);
    assert_eq!(phases[0][2],charge as u64);
    assert_eq!(phases[1],[1,FIXED.len() as u64,0,phases[0][3]+charge as u64,1]);
    assert_eq!(phases[2],[0,FIXED.len() as u64,0,phases[1][3],1]);
    assert_eq!(phases[3],phases[1]);
    assert_eq!(m.put_code(&[]),FIXED.len());
    assert_eq!(m.lowered.entries.get(key),0);
    let after=raw.iter().map(Cell::get).collect::<Vec<_>>();
    assert_eq!(after[..FIXED.len()],FIXED);
    assert_eq!(before[FIXED.len()..16384],after[FIXED.len()..16384]);
    assert!(after[16384..].iter().all(|&x|x==0));
    let mut state = phases.into_iter().flatten().collect::<Vec<_>>();
    for i in 0..3 {
        let same=std::ptr::from_ref(cells[i]).addr()==addresses[i];
        assert!(same);
        state.extend([selected[i] as u64,before[selected[i]],cells[i].get(),u64::from(same)]);
    }
    save("code-before.bin",&before);
    save("code-after.bin",&after);
    save("code-state.bin",&state);
    save("code-input-meta.bin",&[used as u64,charge as u64,state[3],code_room as u64,last_slot as u64,count]);
    println!("original_code_rest actual_lowered_closures={} actual_code_words={} actual_charge={} fixed_reinstalled_twice=true inactive_middle_preserved=true readable_tail_zero=true",count,used,charge);
}
