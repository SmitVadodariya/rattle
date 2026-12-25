// Copyright 2026 Anthropic PBC
// SPDX-License-Identifier: Apache-2.0

//! The extensions `nat`, `char` and `string`: literals, and the operations that answer at literals.

use crate::eval::{Args, Mode, Next, done};
use crate::globals::{ConId, DefId, Extension};
use crate::machine::Machine;
use crate::reads::Read;
use crate::term::{Labels, Node, Tm};
use crate::value::*;
use num_bigint::BigUint;
use std::cell::Cell;
use std::cmp::Ordering;

macro_rules! ops { ($($name:ident = $text:literal),*) => {
    #[allow(clippy::upper_case_acronyms, non_camel_case_types)]
    enum Op { $($name),* }
    $(pub const $name: u8 = Op::$name as u8 + 1;)*
    const NAMES: &[&str] = &[$(concat!("Prim.Native.", $text)),*];
} }
ops!(
    ADD = "Nat.◌+◌",
    MUL = "Nat.◌*◌",
    SUB = "Nat.◌-◌",
    DIV = "Nat.◌/◌",
    MOD = "Nat.◌%◌",
    COMPARE = "Nat.compare",
    POW = "Nat.◌^◌",
    MIN = "Nat.min",
    MAX = "Nat.max",
    AND = "Nat.bit_and",
    OR = "Nat.bit_or",
    XOR = "Nat.bit_xor",
    SHL = "Nat.shift_left",
    SHR = "Nat.shift_right",
    LOG2 = "Nat.log2",
    LEN_UTF8 = "Char.len_utf8",
    APPEND = "String.◌++◌",
    LEN = "String.len",
    COUNT = "String.count",
    STR_COMPARE = "String.compare",
    CHAR_AT = "String.char_at",
    SLICE = "String.slice",
    FIND = "String.find"
);

/// The most bits that a power or a shift may give.
const MAX_BITS: u64 = 1 << 30;

/// `n`, or `usize::MAX` if it does not fit.
fn at_most(n: u64) -> usize {
    usize::try_from(n).unwrap_or(usize::MAX)
}

/// Up to so many bits the factors of two are charged as a shift.
const SHIFTED: u64 = 1 << 23;
/// Up to so many limbs an operation is done again rather than remembered, and a product is made limb by limb.
const SHORT: usize = 16;

/// The extensions of an operation's arguments.
pub fn takes(op: u8) -> &'static [Extension] {
    use Extension::*;
    match op {
        LOG2 => &[Nat],
        LEN_UTF8 => &[Char],
        LEN | COUNT => &[String],
        APPEND | STR_COMPARE | FIND => &[String, String],
        CHAR_AT => &[String, Nat],
        SLICE => &[String, Nat, Nat],
        _ => &[Nat, Nat],
    }
}

#[inline(always)]
pub fn arity(op: u8) -> usize {
    takes(op).len()
}

/// The extension of an operation's answer; none: one of the first three constructors of an enumeration.
pub fn gives(op: u8) -> Option<Extension> {
    match op {
        COMPARE | STR_COMPARE => None,
        APPEND | SLICE => Some(Extension::String),
        CHAR_AT => Some(Extension::Char),
        _ => Some(Extension::Nat),
    }
}

/// The extension's operation number k.
pub fn operation(x: Extension, k: u64) -> Option<u8> {
    let mut ops = match x {
        Extension::Nat => ADD..=LOG2,
        Extension::Char => LEN_UTF8..=LEN_UTF8,
        Extension::String => APPEND..=FIND,
    };
    ops.nth(usize::try_from(k).ok()?)
}

/// The names of the definitions for which an extension's operations are meant, by number.
pub fn operations(extension: &str) -> Vec<&'static str> {
    let ops = |x| (0..).map_while(move |k| operation(x, k));
    let all = crate::load::extension(extension.as_bytes())
        .into_iter()
        .flat_map(ops);
    all.map(|op| NAMES[usize::from(op) - 1]).collect()
}

/// An operation on numerals below 2¹²⁸, if the answer is one too.
#[inline(always)]
fn narrow(op: u8, x: u128, y: u128) -> Option<u128> {
    Some(match op {
        ADD => x.checked_add(y)?,
        MUL => x.checked_mul(y)?,
        SUB => x.saturating_sub(y),
        DIV => x.checked_div(y).unwrap_or(0),
        MOD => x.checked_rem(y).unwrap_or(x),
        POW => x.checked_pow(u32::try_from(y).ok()?)?,
        MIN => x.min(y),
        MAX => x.max(y),
        AND => x & y,
        OR => x | y,
        XOR => x ^ y,
        SHL if y <= x.leading_zeros().min(127).into() => x << y,
        SHR if y < 128 => x >> y,
        SHR => 0,
        LOG2 => x.checked_ilog2().unwrap_or(0).into(),
        _ => return None,
    })
}

/// The same on numerals of one word, if the answer is one too.
#[inline(always)]
pub fn short_answer(op: u8, x: u64, y: u64) -> Option<u64> {
    let n = match op {
        ADD => x.wrapping_add(y),
        MUL => x.checked_mul(y)?,
        SUB => x.saturating_sub(y),
        DIV => x.checked_div(y).unwrap_or(0),
        MOD => x.checked_rem(y).unwrap_or(x),
        POW if x == 2 && y < 63 => 1 << y,
        MIN => x.min(y),
        MAX => x.max(y),
        AND => x & y,
        OR => x | y,
        XOR => x ^ y,
        SHL if y < x.leading_zeros().into() => x << y,
        SHR => x >> y.min(63),
        _ => return None,
    };
    (n <= Val::MAX_NAT).then_some(n)
}

fn limb(r: Run, k: usize) -> u64 {
    r.0.get(k).map_or(0, Cell::get)
}

/// k, if the limbs are those of 2ᵏ.
fn log(r: Run) -> Option<u64> {
    let (top, below) = r.0.split_last().filter(|it| it.0.get().is_power_of_two())?;
    let zero = below.iter().fold(0, |all, w| all | w.get()) == 0;
    zero.then(|| 64 * below.len() as u64 + u64::from(top.get().ilog2()))
}

/// From so many successors on, the tables may have forgotten what gave the first ones.
const LONG_RUN: u64 = 1 << 10;
/// From so many bytes on, a part of a text is not copied.
const LONG: usize = 64;

/// Those of a text: so many, from this byte of the words on.
#[derive(Clone, Copy)]
struct Bytes<'h> {
    words: Run<'h>,
    from: usize,
    len: usize,
}

impl Bytes<'_> {
    fn byte(self, at: usize) -> u8 {
        (limb(self.words, (self.from + at) / 8) >> ((self.from + at) % 8 * 8)) as u8
    }

    /// The k-th eight, with zeros past the end.
    fn word(self, k: usize) -> u64 {
        let (at, bits) = (self.from / 8 + k, self.from % 8 * 8);
        let word = limb(self.words, at) >> bits | limb(self.words, at + 1) << 1 << (63 - bits);
        word & !u64::MAX.unbounded_shl(8 * self.len.saturating_sub(8 * k).min(8) as u32)
    }

    fn between(self, from: usize, to: usize) -> Vec<u8> {
        let (from, len) = (self.from + from, to.saturating_sub(from));
        let part = Bytes { from, len, ..self };
        let mut all = Vec::with_capacity(len + 8);
        (0..len.div_ceil(8)).for_each(|k| all.extend_from_slice(&part.word(k).to_le_bytes()));
        all.truncate(len);
        all
    }

    /// A character begins here, or the text ends.
    fn begins(self, at: usize) -> bool {
        at == self.len || self.byte(at) & 0xC0 != 0x80
    }

    fn char_at(self, at: usize) -> Option<char> {
        let end = (at + 1..=self.len).find(|&end| self.begins(end))?;
        str::from_utf8(&self.between(at, end)).ok()?.chars().next()
    }
}

impl<'h> Machine<'h> {
    fn first_con(&self, x: Extension) -> Option<ConId> {
        Some(self.g.data(self.g.sort_of(x)?).first_con)
    }

    #[inline(always)]
    fn of_narrow(&mut self, n: u128) -> Val {
        match u64::try_from(n) {
            Ok(n) if n <= Val::MAX_NAT => Val::nat(n),
            _ => self.wide(2, |k| (n >> (64 * k)) as u64),
        }
    }

    #[inline(always)]
    fn as_narrow(&self, v: Val) -> Option<u128> {
        if let Some(n) = v.as_nat() {
            return Some(n.into());
        }
        let limbs = self.as_kind(v, &[Kind::Big]);
        let high = if limbs.len() == 2 { limbs.get(1).0 } else { 0 };
        (limbs.len() <= 2).then(|| u128::from(high) << 64 | u128::from(limbs.get(0).0))
    }

    fn as_wide(&mut self, v: Val) -> BigUint {
        if let Some(n) = v.as_nat() {
            return n.into();
        }
        let limbs = self.as_kind(v, &[Kind::Big]);
        self.meter.tick(limbs.len() as u64 / 4);
        BigUint::new(
            limbs
                .iter()
                .flat_map(|w| [w.0 as u32, (w.0 >> 32) as u32])
                .collect(),
        )
    }

    fn of_wide(&mut self, n: &BigUint) -> Val {
        let limbs = n.to_u64_digits();
        self.wide(limbs.len(), |k| limbs[k])
    }

    fn text(&mut self, bytes: &[u8]) -> Val {
        self.meter.tick(bytes.len() as u64 / 64);
        let word = |c: &[u8]| Val(c.iter().rev().fold(0, |w, &b| w << 8 | u64::from(b)));
        let len = u32::try_from(bytes.len()).unwrap_or_else(|_| self.meter.too_wide());
        self.mk(Kind::Str, len, bytes.chunks(8).map(word))
    }

    fn bytes(&self, v: Val) -> Bytes<'h> {
        let (header, parts) = (self.header(v), self.parts(v));
        let (words, from) = match header.kind() {
            Kind::Slice => (self.parts(parts.get(0)), parts.get(1).0 as usize),
            _ => (self.as_kind(v, &[Kind::Str]), 0),
        };
        Bytes {
            words,
            from,
            len: header.aux() as usize,
        }
    }

    fn as_text(&mut self, v: Val) -> String {
        let all = self.bytes(v);
        self.meter.tick(all.len as u64 / 64);
        String::from_utf8(all.between(0, all.len)).expect("a text")
    }

    /// The bytes of the text between these places; many are not copied.
    fn slice(&mut self, v: Val, from: usize, to: usize) -> Val {
        let all = self.bytes(v);
        if to < from + LONG || cfg!(antt_plain_way) {
            return self.text(&all.between(from, to));
        }
        let whole = if self.kind(v) == Kind::Slice {
            self.part(v, 0)
        } else {
            v
        };
        match to - from == self.aux(whole) as usize {
            true => whole,
            false => self.mk(
                Kind::Slice,
                (to - from) as u32,
                [whole, Val((all.from + from) as u64)],
            ),
        }
    }

    fn order_of_texts(&mut self, a: Val, b: Val) -> Ordering {
        let key = [a.0, b.0];
        if let known @ 1.. = self.ordered.get(key) {
            return known.cmp(&2);
        }
        let (a, b) = (self.bytes(a), self.bytes(b));
        let words = a.len.min(b.len) / 8 + 1;
        let same = (0..words).take_while(|&k| a.word(k) == b.word(k)).count();
        self.meter.tick(same as u64 / 2);
        let [x, y] = [a, b].map(|it| {
            if same < words {
                it.word(same).swap_bytes()
            } else {
                0
            }
        });
        let order = x.cmp(&y).then(a.len.cmp(&b.len));
        if same >= LONG {
            self.ordered.put(key, (order as i8 + 2) as u64);
        }
        order
    }

    /// A wide numeral or a text that is written: made once.
    pub(crate) fn literal_text(&mut self, t: Tm) -> Val {
        let own = u64::from(self.terms.flags(t) & crate::term::SYM != 0) * SYM;
        let thunk = self.make(Kind::Thunk, Tag::Cell, t.0, own, [Lenv::NONE.word()]);
        if self.cell(thunk) == Val::NONE {
            let v = match self.terms.node(t) {
                Node::Big(digits) => self.of_wide(&BigUint::from_slice(digits)),
                Node::Str(s) => self.text(&self.terms.bytes(s)),
                _ => unreachable!(),
            };
            self.set_cell(thunk, v);
        }
        self.cell(thunk)
    }

    /// Whether two literals of one sort are equal.
    pub fn same_literal(&mut self, a: Val, b: Val) -> bool {
        if a == b || a.tag() != Tag::Lit || b.tag() != Tag::Lit {
            return a == b;
        }
        assert!((self.kind(a) == Kind::Big) == (self.kind(b) == Kind::Big));
        match self.kind(a) {
            Kind::Big => self.header(a) == self.header(b) && self.same_limbs(a, b),
            _ => self.aux(a) == self.aux(b) && self.order_of_texts(a, b).is_eq(),
        }
    }

    fn same_limbs(&mut self, a: Val, b: Val) -> bool {
        let (key, x, y) = ([a.0, b.0], self.parts(a), self.parts(b));
        if let known @ 1.. = self.ordered.get(key) {
            return known == 2;
        }
        let same = x.iter().zip(y.iter()).take_while(|(p, q)| p == q).count();
        self.meter.tick(same as u64 / 16);
        if same >= LONG {
            self.ordered.put(key, 1 + u64::from(same == x.len()));
        }
        same == x.len()
    }

    pub fn is_literal(v: Val) -> bool {
        matches!(v.tag(), Tag::Nat | Tag::Lit) || matches!(v.as_imm(), Some((Imm::Char, _)))
    }

    /// A literal with its outermost constructor written out.
    #[inline(always)]
    pub fn peel(&mut self, v: Val) -> (ConId, Run<'h>) {
        match v.as_nat() {
            Some(0) => (self.zero, Run::EMPTY),
            Some(n) => (ConId(self.zero.0 + 1), self.raw([Val::nat(n - 1)])),
            None => self.peel_slow(v),
        }
    }

    fn peel_slow(&mut self, v: Val) -> (ConId, Run<'h>) {
        self.meter.probe();
        let it = self.peeled(v);
        self.as_con(it).expect("a constructor")
    }

    /// The same of a character, a text or a wide numeral, as a value, which is made once.
    #[cold]
    pub(crate) fn peeled(&mut self, v: Val) -> Val {
        if let known @ 1.. = self.literals.get([v.0]) {
            return Val(known);
        }
        let it = if let Some((Imm::Char, c)) = v.as_imm() {
            let none = Labels(self.terms.build(&mut self.pen).list(&[]).0);
            let proof = self.mk(Kind::Rec, none.0, []);
            let con = self.first_con(Extension::Char).expect("bound");
            self.mk(Kind::Con, con.0, [Val::nat(c.into()), proof])
        } else if self.kind(v) == Kind::Big {
            let (limbs, mut borrow) = (self.limbs(v), true);
            let less = self.wide(limbs.len(), |k| {
                let word;
                (word, borrow) = limb(limbs, k).overflowing_sub(borrow.into());
                word
            });
            self.mk(Kind::Con, self.zero.0 + 1, [less])
        } else {
            let nil = self.first_con(Extension::String).expect("bound");
            let all = self.bytes(v);
            match all.char_at(0) {
                Some(c) => {
                    let rest = self.slice(v, c.len_utf8(), all.len);
                    self.mk(Kind::Con, nil.0 + 1, [Val::imm(Imm::Char, c.into()), rest])
                }
                None => Val::con0(nil.0),
            }
        };
        self.literals.put([v.0], it.0);
        it
    }

    /// The numeral that `zero`, or `suc` of a small numeral, is.
    #[inline(always)]
    pub(crate) fn fold(&self, c: ConId, fields: Run) -> Option<Val> {
        match c.0.wrapping_sub(self.zero.0) {
            _ if cfg!(antt_plain_way) => None,
            0 => Some(Val::nat(0)),
            1 => fields
                .get(0)
                .as_nat()
                .filter(|&n| n < Val::MAX_NAT)
                .map(|n| Val::nat(n + 1)),
            _ => None,
        }
    }

    pub(crate) fn bound_zero(&self) -> ConId {
        self.first_con(Extension::Nat)
            .unwrap_or(ConId(u32::MAX - 1))
    }

    /// Does the type of the proof of a character of this number compute to the record type with no fields?
    fn is_scalar(&mut self, n: u64) -> bool {
        if self.scalars.get([n + 1]) == 0 {
            let (sort, mark) = (self.g.sort_of(Extension::Char).expect("bound"), self.sp);
            let ty = self.data_decl(sort).info().cons[0].fields[1];
            let env = self.frame(Lenv::NONE, [Val::nat(n)]);
            let ty = self.eval(env, ty);
            let holds = self.open_record(ty).is_ok_and(|it| it.2.is_empty());
            self.sp = mark;
            self.scalars.put([n + 1], 1 + u64::from(holds));
        }
        self.scalars.get([n + 1]) == 2
    }

    /// Is it so of each character that is written here? All others are taken out of texts, or folded after that test.
    pub(crate) fn writes_scalars(&mut self, t: Tm) -> bool {
        match self.terms.node(t) {
            Node::Char(c) => self.is_scalar(c.into()),
            Node::Str(s) if self.scalars.get([u64::MAX - u64::from(s.0)]) == 0 => {
                let (text, mut last) = (self.terms.bytes(s), [None; 256]);
                self.meter.tick(text.len() as u64 / 64);
                let mut all = str::from_utf8(&text).expect("a text").chars();
                let holds = all.all(|c| {
                    last[c as usize % 256].replace(c) == Some(c) || self.is_scalar(c.into())
                });
                if holds {
                    self.scalars.put([u64::MAX - u64::from(s.0)], 2);
                }
                holds
            }
            _ => true,
        }
    }

    /// The exact narrow typed shape for counting a closed unary constructor
    /// spine in a demanded Nat normal form. No source names/fixture ids,
    /// method unfolding, dependent motive, parameters, indices, dimensions,
    /// captured values, alternate hypotheses or other operators are admitted.
    fn closed_unary_nat_method(&mut self, cases: Val, allowed_flags: u64) -> Option<(ConId, ConId, Tm)> {
        if cfg!(antt_plain_way)
            || cases.tag() != Tag::Lam
            || cases.flags() & !allowed_flags != 0
            || self.kind(cases) != Kind::Cases
            || self.header(cases).len() != 1
            || Lenv::of(self.part(cases, 0)).held().0 != 0
        {
            return None;
        }
        let t = Tm(self.aux(cases));
        if !self.terms.closed(t) {
            return None;
        }
        let (elim, shared) = self.terms.app(t)?;
        let Node::Elim(owner, 0, _, 3, 0) = self.terms.node(elim) else {
            return None;
        };
        if shared.len() != 3 {
            return None;
        }
        let nat = self.g.sort_of(Extension::Nat)?;
        // This specialization does not introduce new declaration reads.
        // The original evaluation has already read both data declarations.
        if !self.reads.has(Read::Text, owner.0) || !self.reads.has(Read::Text, nat.0) {
            return None;
        }
        let data = self.g.data(owner);
        let native = self.g.data(nat);
        if data.levels != 0 || !data.params.is_empty()
            || data.sorts.len() != 1 || !data.sorts[0].indices.is_empty()
            || data.cons.len() != 2 || !data.derived.get()?.plain
            || native.first_con != self.zero
            || data.cons[0].sort != 0 || data.cons[1].sort != 0
            || data.cons[0].dims != 0 || data.cons[1].dims != 0
            || !data.cons[0].fields.is_empty() || data.cons[1].fields.len() != 1
        {
            return None;
        }
        let rec = data.info().cons[1].recs.first()?.as_ref()?;
        if rec.sort != 0 || rec.doms != 0 || !rec.indices.is_empty() {
            return None;
        }
        let (one, motive) = self.terms.lams(shared[0]);
        if one != 1 || !matches!(self.terms.node(motive), Node::Data(d, 0, _) if d == nat) {
            return None;
        }
        if !matches!(self.terms.node(shared[1]), Node::Nat(0))
            && !matches!(self.terms.node(shared[1]), Node::Con(c, xs) if c == self.zero && xs.is_empty())
        {
            return None;
        }
        Some((data.first_con, ConId(data.first_con.0 + 1), shared[2]))
    }

    fn unary_nat_cases(&mut self, cases: Val) -> Option<(ConId, ConId, u64)> {
        let (zero, suc, step) = self.closed_unary_nat_method(cases, 0)?;
        let (two, mut method) = self.terms.lams(step);
        if two != 2 {
            return None;
        }
        let mut many = 0;
        while let Node::Con(c, [argument]) = self.terms.node(method) {
            self.tick();
            if c.0 != self.zero.0 + 1 || many == 64 {
                return None;
            }
            many += 1;
            method = *argument;
        }
        if many == 0 || !matches!(self.terms.node(method), Node::Var(0)) {
            return None;
        }
        Some((zero, suc, many))
    }

    /// None of the outer option means an unsupported head. The inner None
    /// means the actual admitted nullary constructor.
    fn unary_nat_link(&self, head: Val, zero: ConId, suc: ConId) -> Option<Option<Val>> {
        if head.flags() != 0 {
            return None;
        }
        if head.tag() == Tag::Con0 && head.payload() == zero.0 as usize {
            return Some(None);
        }
        if head.tag() != Tag::Con || self.aux(head) != suc.0 || self.header(head).len() != 1 {
            return None;
        }
        let tail = self.part(head, 0);
        if tail.flags() != 0 || tail.as_unmade().is_some() {
            return None;
        }
        Some(Some(tail))
    }

    /// Only a previously verified exact sparse anchor from this task's
    /// charged fixed cache. No ordinary fresh heap Memo allocation.
    fn unary_nat_suffix(&mut self, cases: Val, head: Val) -> Option<u64> {
        self.unary_anchor_get(cases, head)
    }

    /// Demand-preserving reduction of this exact unary structurally recursive
    /// typed Nat method. The caller already demands full Nat normalization.
    /// Evaluate real constructor heads in the same order with existing force,
    /// keep no path vector, reject any other actual form. Publish exact
    /// suffix memos only after a completed immediate result.
    fn unary_nat_literal(&mut self, v: Val) -> Option<Val> {
        if cfg!(antt_plain_way)
            || v.tag() != Tag::Flex
            || v.flags() != 0
            || v.as_unmade().is_some()
            || self.kind(v) != Kind::Elim
            || self.header(v).len() != 2
            || self.aux(v) != 0
            || self.cell(v) != Val::NONE
        {
            return None;
        }
        self.meter.probe();
        self.tick();
        let cases = self.part(v, 1);
        let (zero, suc, many) = self.unary_nat_cases(cases)?;
        let first = self.part(v, 0);
        if first.flags() != 0 || first.as_unmade().is_some() {
            return None;
        }
        let mut head = self.force(first);
        let root = head;
        let mut seen = 0u64;
        let mut n = 0u64;
        let result = loop {
            self.tick();
            let link = self.unary_nat_link(head, zero, suc)?;
            let Some(tail) = link else { break n };
            if let Some(known) = self.unary_nat_suffix(cases, head) {
                if known < many {
                    return None;
                }
                break n.checked_add(known).filter(|n| *n <= Val::MAX_NAT)?;
            }
            n = n.checked_add(many).filter(|n| *n <= Val::MAX_NAT)?;
            seen += 1;
            head = self.force(tail);
        };

        // Before installing any memo, independently inspect the available
        // original spine prefix and any already known immediate suffixes.
        // A contrary cached value causes no experimental write at all.
        let (mut head, mut n, mut available) = (root, result, 0u64);
        for _ in 0..seen {
            self.tick();
            let Some(Some(tail)) = self.unary_nat_link(head, zero, suc) else { break };
            if self.unary_nat_suffix(cases, head).is_some_and(|known| known != n) {
                return None;
            }
            available += 1;
            let Some(next) = self.at_hand(tail) else { break };
            let Some(remaining) = n.checked_sub(many) else { break };
            (head, n) = (next, remaining);
        }
        if self.cell(v) != Val::NONE {
            return None;
        }

        // Replay only the validated prefix, with unchanged original data
        // cells and no new force. Sample one exact rank per 16 links; the
        // fully charged fixed cache may forget other exact hints, not grow.
        let (mut head, mut n) = (root, result);
        for _ in 0..available {
            self.tick();
            let Some(Some(tail)) = self.unary_nat_link(head, zero, suc) else { break };
            if n % (many * 16) == 0 {
                self.unary_anchor_put(cases, head, n);
            }
            let Some(next) = self.at_hand(tail) else { break };
            let Some(remaining) = n.checked_sub(many) else { break };
            (head, n) = (next, remaining);
        }
        let answer = Val::nat(result);
        self.set_cell(v, answer);
        Some(answer)
    }

    fn literal_head(&mut self, x: Extension, v: Val) -> Val {
        if matches!(x, Extension::Nat) {
            if let Some(literal) = self.unary_nat_literal(v).or_else(|| self.additive_nat_literal(v)) {
                return literal;
            }
        }
        self.force(v)
    }

    /// A helper's body is not part of a speculative read. Only narrow the
    /// fold after ordinary evaluation has already recorded that immutable body
    /// in the current answer. Require the actual structural length function:
    /// one closed lambda, a one-field same-inductive elimination to Nat,
    /// zero at nil and one Nat successor of the recursive hypothesis at cons.
    /// A named helper with a seal, late/unread body, symbol-dependent term,
    /// arbitrary computation or other result remains on the ordinary path.
    fn already_read_closed_nat_length(&self, fun: DefId, nil: ConId) -> Option<()> {
        if !self.reads.has(Read::Body, fun.0) { return None; }
        let def = self.g.def(fun);
        let crate::globals::Body::Defined(helper) = def.body else { return None };
        if def.levels != 0 || !self.terms.closed(helper) || self.terms.flags(helper) != 0 {
            return None;
        }
        let (binders, body) = self.terms.lams(helper);
        if binders != 1 { return None; }
        let (cases, &[scrutinee]) = self.terms.app(body)? else { return None };
        if self.terms.var(scrutinee) != Some(0) { return None; }
        let (head, shared) = self.terms.app(cases)?;
        let Node::Elim(owner, 0, ls, 3, 0) = self.terms.node(head) else { return None };
        if shared.len() != 3 || !self.terms.levels(ls).is_empty()
            || !self.reads.has(Read::Text, owner.0)
            || self.g.data(owner).first_con != nil
        { return None; }
        let nat = self.g.sort_of(Extension::Nat)?;
        if !self.reads.has(Read::Text, nat.0) { return None; }
        let (one, motive) = self.terms.lams(shared[0]);
        if one != 1 || !matches!(self.terms.node(motive), Node::Data(d, 0, _) if d == nat) {
            return None;
        }
        if !matches!(self.terms.node(shared[1]), Node::Nat(0))
            && !matches!(self.terms.node(shared[1]), Node::Con(c, xs) if c == self.zero && xs.is_empty())
        { return None; }
        let (two, method) = self.terms.lams(shared[2]);
        if two != 2 { return None; }
        let Node::Con(c, &[argument]) = self.terms.node(method) else { return None };
        (c.0 == self.zero.0 + 1 && self.terms.var(argument) == Some(0)).then_some(())
    }

    /// A closed, nondependent right fold at Nat: zero; then ADD(f(tail), hyp).
    /// Keep demand left-to-right; fallback does not fabricate a head or a zero.
    /// Only exact, bound native addition at monomorphic NO-level arguments.
    fn add_fold_shape(&mut self, cases: Val) -> Option<(ConId, ConId, DefId, Tm)> {
        let (nil, cons, step) = self.closed_unary_nat_method(cases, SYM)?;
        let (binders, body) = self.terms.lams(step);
        if binders != 2 { return None; }
        let (f, &[left, right]) = self.terms.app(body)? else { return None };
        let (add, levels) = self.terms.def(f)?;
        if !self.terms.levels(levels).is_empty() || self.g.def(add).levels != 0
            || self.terms.var(right) != Some(0) || self.terms.mask(left) & 1 != 0
            || self.terms.loose(left) > 2
        { return None; }

        // Only a direct monomorphic closed function of the actual tail, with
        // optional bound Nat successor constructors. Do not look through user
        // code, invert calls, compute a formula or depend on names/fixture IDs.
        let mut term = left;
        let mut depth = 0;
        while let Node::Con(c, [arg]) = self.terms.node(term) {
            self.tick();
            if c.0 != self.zero.0 + 1 || depth == 64 { return None; }
            term = *arg;
            depth += 1;
        }
        let (fun, &[arg]) = self.terms.app(term)? else { return None };
        let (fun, ls) = self.terms.def(fun)?;
        if !self.terms.levels(ls).is_empty() || self.terms.var(arg) != Some(1) {
            return None;
        }
        self.already_read_closed_nat_length(fun, nil)?;
        // call_anew checks a sealed alias before dispatching a native op.
        // Match only the ordinary non-alias path of an already-read sealed
        // definition. Do not create a new interface dependency to speculate.
        if !self.reads.has(Read::Interface, add.0) { return None; }
        let row = self.def_row(add);
        if !row.sealed() || row.alias() || row.op != ADD { return None; }
        Some((nil, cons, add, left))
    }

    /// The caller is already demanding an actual Nat literal; the left term
    /// is run normally on the actual field, then exactly the right hypothesis
    /// is demanded. At a neutral, non-narrow value or missing evidence, hand
    /// the untouched outer elimination back to the ordinary evaluator.
    fn additive_nat_literal(&mut self, v: Val) -> Option<Val> {
        if cfg!(antt_plain_way) || v.tag() != Tag::Flex || v.flags() & !SYM != 0
            || v.as_unmade().is_some() || self.kind(v) != Kind::Elim || self.header(v).len() != 2
            || self.aux(v) != 0 || self.cell(v) != Val::NONE
        { return None; }
        let cases = self.part(v, 1);
        if cases.flags() != v.flags() { return None; }
        let (nil, cons, add, left) = self.add_fold_shape(cases)?;
        if Lenv::of(self.part(cases, 0)) != Lenv::NONE { return None; }
        let first = self.part(v, 0);
        if first.flags() != 0 || first.as_unmade().is_some() { return None; }
        let lv = Lenv::of(self.part(cases, 0));
        let mut current = first;
        let mut sum = 0u64;
        let mut did_add = false;
        loop {
            self.meter.probe();
            self.tick();
            let head = self.force(current);
            let Some(tail) = self.unary_nat_link(head, nil, cons)? else { break };
            // Index 1 is tail; index 0 has been statically proved unused.
            // Use the regular term evaluator and Nat literal conversion. No
            // alternate evaluation of an unavailable left or eager next tail.
            let mark = self.sp;
            let env = self.frame(lv, [tail, Val::NONE]);
            let suspended = self.eval(env, left);
            self.sp = mark;
            let n = self.literal(Extension::Nat, suspended)?.as_nat()?;
            sum = sum.checked_add(n).filter(|n| *n <= Val::MAX_NAT)?;
            did_add = true;
            current = tail;
        }
        if self.cell(v) != Val::NONE { return None; }
        if did_add { self.answered(add); }
        let result = Val::nat(sum);
        // A symbol-bearing term can change under future held assumptions.
        // Return the current demanded Nat only; never install it on that cell.
        if v.flags() == 0 { self.set_cell(v, result); }
        Some(result)
    }

    /// The literal that a value of a bound sort equals, if any.
    pub fn literal(&mut self, x: Extension, v: Val) -> Option<Val> {
        self.meter.probe();
        let (mut v, mut sucs, mut text) = (self.literal_head(x, v), 0u64, String::new());
        let start = v;
        let (mut marks, mut rests, mut links) = (Vec::new(), Vec::new(), 0u64);
        let mut makers = Vec::new();
        while !Self::is_literal(v) {
            self.tick();
            if let known @ 1.. = self.literals.get([v.0]) {
                v = Val(known);
                break;
            }
            if sucs % 16 == 8 {
                marks.push((v, sucs));
            }
            let (_, fields) = self.as_con(v)?;
            v = match (x, fields.len()) {
                (Extension::Nat, 0) => Val::nat(0),
                (Extension::Nat, _) => {
                    if fields.get(0).waits() && makers.len() as u64 <= sucs / 16 {
                        makers.push(fields.get(0));
                    }
                    sucs += 1;
                    self.literal_head(x, fields.get(0))
                }
                (Extension::Char, _) => {
                    let n = self.literal(Extension::Nat, fields.get(0))?.as_nat()?;
                    let c = char::from_u32(n.try_into().ok()?).filter(|_| self.is_scalar(n))?;
                    Val::imm(Imm::Char, c.into())
                }
                (Extension::String, 0) => self.text(&[]),
                (Extension::String, _) => {
                    if links == 0 || links >= 16 && links.is_power_of_two() {
                        rests.push((v, text.len()));
                    }
                    links += 1;
                    let (_, c) = self.literal(Extension::Char, fields.get(0))?.as_imm()?;
                    text.push(char::from_u32(c)?);
                    self.force(fields.get(1))
                }
            };
        }
        // (a long run of constructors is not gone through again, nor made again from a later link on)
        for (link, above) in marks {
            let n = self.arithmetic(ADD, v, Val::nat(sucs - above));
            self.literals.put([link.0], n.0);
            // The original traversal already obtained this exact suffix.
            // Existing marks bound each replay to the actual next 16
            // constructors, stopping before the measured end of traversal.
            if !cfg!(antt_plain_way)
                && matches!(x, Extension::Nat)
                && let Some(n) = n.as_nat()
            {
                self.share_closed_nat_segment(link, n, (sucs - above).min(16));
            }
        }
        if sucs >= LONG_RUN && !cfg!(antt_plain_way) {
            makers.into_iter().for_each(|it| self.keep_row(it));
        }
        if sucs > 0 {
            v = self.arithmetic(ADD, v, Val::nat(sucs));
            // Before the first original mark there are at most eight
            // already-traversed successors. Do not walk the cached base.
            if !cfg!(antt_plain_way)
                && matches!(x, Extension::Nat)
                && let Some(n) = v.as_nat()
            {
                self.share_closed_nat_segment(start, n, sucs.min(8));
            }
        }
        if !text.is_empty() {
            text += &self.as_text(v);
            for (link, from) in rests.into_iter().rev() {
                v = self.text(&text.as_bytes()[from..]);
                self.literals.put([link.0], v.0);
            }
        }
        Some(v)
    }

    /// Share an exact immediate suffix only along a bounded prefix of the
    /// already-traversed bound Nat constructors. No additional force,
    /// construction, retained roots or relaxed limits. Save the known next
    /// head before overwriting an eligible elimination's filled cell.
    fn share_closed_nat_segment(&mut self, mut link: Val, mut n: u64, span: u64) {
        for _ in 0..span {
            self.tick();
            if n == 0
                || link.tag() != Tag::Con
                || link.flags() != 0
                || self.aux(link).wrapping_sub(self.zero.0) != 1
                || self.header(link).len() != 1
            {
                break;
            }
            let maker = self.part(link, 0);
            if maker.flags() != 0 || maker.as_unmade().is_some() {
                break;
            }
            let Some(next) = self.at_hand(maker) else { break };
            let tail = n - 1;
            // A cached immediate must independently match the exact tail;
            // a constructor must be a genuine closed Nat successor or zero.
            let valid = match next.tag() {
                Tag::Nat => next.as_nat() == Some(tail),
                Tag::Con0 => tail == 0 && next.payload() == self.zero.0 as usize,
                Tag::Con => tail != 0
                    && next.flags() == 0
                    && self.aux(next).wrapping_sub(self.zero.0) == 1
                    && self.header(next).len() == 1,
                _ => false,
            };
            if !valid {
                break;
            }
            if maker.tag() == Tag::Flex
                && self.kind(maker) == Kind::Elim
                && self.cell(maker) != Val::NONE
            {
                self.set_cell(maker, Val::nat(tail));
            }
            (link, n) = (next, tail);
        }
    }

    fn ordering(&mut self, d: DefId, o: Ordering) -> Val {
        self.def_row(d).answer(o)
    }

    /// The first constructor of the type in which the operation `d` answers.
    pub(crate) fn first_answer(&self, d: DefId) -> ConId {
        let mut ty = self.g.def(d).ty;
        loop {
            ty = match self.terms.node(ty) {
                Node::Sub(a, ..) | Node::Pi(_, a) => a,
                Node::Data(e, ..) => return self.data_decl(e).first_con,
                _ => unreachable!("a data type"),
            }
        }
    }

    fn limbs(&mut self, v: Val) -> Run<'h> {
        match v.as_nat() {
            Some(0) => Run::EMPTY,
            Some(n) => self.raw([Val(n)]),
            None => {
                self.meter.tick(self.header(v).len() as u64 / 8);
                self.as_kind(v, &[Kind::Big])
            }
        }
    }

    fn order(&mut self, x: Val, y: Val) -> Ordering {
        let (a, b) = (self.limbs(x), self.limbs(y));
        let high_first = |r: Run<'h>| r.iter().rev().map(|w| w.0);
        a.len()
            .cmp(&b.len())
            .then_with(|| high_first(a).cmp(high_first(b)))
    }

    /// The answers that take one pass over the limbs.
    fn in_one_pass(&mut self, op: u8, x: Val, y: Val) -> Option<Val> {
        let (a, b) = (self.limbs(x), self.limbs(y));
        let left = |m: &mut Self, r: Run, by: u64| {
            if by + 64 * r.len() as u64 > MAX_BITS + 64 {
                m.meter.too_wide()
            }
            let (words, bits, mut low) = (at_most(by / 64), by % 64, 0);
            m.wide(words + r.len() + 1, |k| {
                let high = limb(r, k.wrapping_sub(words));
                high << bits | std::mem::replace(&mut low, high) >> 1 >> (63 - bits)
            })
        };
        let right = |m: &mut Self, by: u64| {
            let (rest, bits) = (a.from(a.len().min(at_most(by / 64))), by % 64);
            m.wide(rest.len(), |k| {
                limb(rest, k) >> bits | limb(rest, k + 1) << 1 << (63 - bits)
            })
        };
        let (long, mut carry) = (a.len().max(b.len()), false);
        let mut step = |f: fn(u64, u64, bool) -> (u64, bool), k| {
            let word;
            (word, carry) = f(limb(a, k), limb(b, k), carry);
            word
        };
        Some(match op {
            ADD => self.wide(long + 1, |k| step(u64::carrying_add, k)),
            SUB if self.order(x, y).is_le() => Val::nat(0),
            SUB => self.wide(long, |k| step(u64::borrowing_sub, k)),
            MUL if let Some(k) = log(b) => left(self, a, k),
            MUL if let Some(k) = log(a) => left(self, b, k),
            MUL if a.len().min(b.len()) <= SHORT => {
                let mut carry = 0u128;
                self.meter.tick((a.len() * b.len()) as u64 / 4);
                self.wide(a.len() + b.len(), |k| {
                    let (mut sum, mut over) = (carry, 0u128);
                    for i in (k + 1).saturating_sub(b.len())..a.len().min(k + 1) {
                        let (more, past) = sum
                            .overflowing_add(u128::from(limb(a, i)) * u128::from(limb(b, k - i)));
                        (sum, over) = (more, over + u128::from(past));
                    }
                    carry = sum >> 64 | over << 64;
                    sum as u64
                })
            }
            DIV => right(self, log(b)?),
            MOD => {
                let (last, mask) = (b.len().checked_sub(1)?, (1 << (log(b)? % 64)) - 1);
                self.wide(b.len().min(a.len()), |k| {
                    limb(a, k) & if k == last { mask } else { !0 }
                })
            }
            POW if let Some(k) = log(a) => {
                let one = self.raw([Val(1)]);
                left(self, one, k.checked_mul(y.as_nat()?)?.min(2 * MAX_BITS))
            }
            MIN => {
                if self.order(x, y).is_le() {
                    x
                } else {
                    y
                }
            }
            MAX => {
                if self.order(x, y).is_ge() {
                    x
                } else {
                    y
                }
            }
            AND => self.wide(a.len().min(b.len()), |k| limb(a, k) & limb(b, k)),
            OR => self.wide(long, |k| limb(a, k) | limb(b, k)),
            XOR => self.wide(long, |k| limb(a, k) ^ limb(b, k)),
            SHL if a.is_empty() => x,
            SHL => left(self, a, y.as_nat().unwrap_or(u64::MAX).min(2 * MAX_BITS)),
            SHR => right(self, y.as_nat().unwrap_or(u64::MAX)),
            _ => return None,
        })
    }

    /// The steps that the extension charges for the operation (native-extensions.md).
    fn cost_of(&mut self, op: u8, x: Val, y: Val) -> u64 {
        let (a, b) = (self.limbs(x), self.limbs(y));
        let bits = |r: Run| {
            64 * r.len() as u64 - u64::from(limb(r, r.len().wrapping_sub(1)).leading_zeros() % 64)
        };
        let [m, n] = [a, b].map(|r| bits(r).div_ceil(8) / 8 + 1);
        let square = |bits: u64| (bits / 64 + 1) * (bits / 64 + 1) / 3;
        let within = |bits: Option<u64>| bits.filter(|&all| all <= MAX_BITS);
        match op {
            DIV | MOD if log(b).is_some() => (m * n).min(m + n),
            MUL if 64 * (m + n) <= SHIFTED && log(a).or(log(b)).is_some() => (m * n).min(m + n),
            MUL | DIV | MOD => m * n,
            POW if bits(a) > 1 => {
                let zeros = a.iter().take_while(|w| w.0 == 0).count();
                let twos = 64 * zeros as u64 + u64::from(limb(a, zeros).trailing_zeros());
                let times = |bits: u64| within(bits.checked_mul(y.as_nat()?));
                let odd = times(Some(bits(a) - twos).filter(|&odd| odd > 1).unwrap_or(0));
                match odd.zip(times(twos)) {
                    Some((odd, moved)) if odd + moved <= SHIFTED => {
                        m + n + square(odd) + moved / 64
                    }
                    Some((odd, moved)) if odd + moved + u64::from(odd == 0) <= MAX_BITS => {
                        m + n + square(odd + moved)
                    }
                    _ => u64::MAX,
                }
            }
            SHL if !a.is_empty() => match within(y.as_nat().map(|by| by + bits(a))) {
                Some(all) if all <= SHIFTED => n + all / 64,
                all => all.map_or(u64::MAX, square),
            },
            _ => m + n,
        }
    }

    fn arithmetic(&mut self, op: u8, x: Val, y: Val) -> Val {
        if let (Some(a), Some(b)) = (self.as_narrow(x), self.as_narrow(y))
            && let Some(n) = narrow(op, a, b)
        {
            return self.of_narrow(n);
        }
        if op == LOG2 {
            self.meter.tick_steps(1);
            let limbs = self.as_kind(x, &[Kind::Big]);
            let below = limbs.len() - 1;
            return Val::nat(64 * below as u64 + u64::from(limb(limbs, below).ilog2()));
        }
        let cost = self.cost_of(op, x, y);
        // (the limbs that are read and written make up the rest)
        self.meter.tick_steps(cost - cost / 8);
        if let Some(n) = self.in_one_pass(op, x, y) {
            return n;
        }
        let (a, b) = (self.as_wide(x), self.as_wide(y));
        let (small, zero) = (y.as_nat(), BigUint::ZERO);
        let mut within = |bits: Option<u64>| {
            bits.filter(|&n| n <= MAX_BITS)
                .unwrap_or_else(|| self.meter.too_wide())
        };
        let n = match op {
            MUL => a * b,
            DIV if b == zero => zero,
            MOD if b == zero => a,
            DIV => a / b,
            MOD => a % b,
            POW if a.bits() <= 1 => a,
            POW => {
                let twos = a.trailing_zeros().expect("not zero");
                let (odd, e) = (a >> twos, within(small));
                within((odd.bits() + twos).checked_mul(e));
                odd.pow(e as u32) << (twos * e)
            }
            _ => unreachable!(),
        };
        self.of_wide(&n)
    }

    /// The operation's answer at literals.
    fn answer(&mut self, op: u8, d: DefId, args: &[Val]) -> Val {
        self.answered(d);
        match op {
            COMPARE => {
                let o = self.order(args[0], args[1]);
                self.ordering(d, o)
            }
            LOG2 => self.arithmetic(op, args[0], Val::nat(0)),
            ..LOG2 => self.arithmetic(op, args[0], args[1]),
            LEN_UTF8 => {
                let c = args[0].as_imm().and_then(|c| char::from_u32(c.1));
                Val::nat(c.expect("a character").len_utf8() as u64)
            }
            STR_COMPARE => {
                let order = self.order_of_texts(args[0], args[1]);
                self.ordering(d, order)
            }
            _ => self.on_a_text(op, args),
        }
    }

    fn on_a_text(&mut self, op: u8, args: &[Val]) -> Val {
        let (all, count) = (self.bytes(args[0]), |n: usize| Val::nat(n as u64));
        let place = |k: usize| {
            args[k]
                .as_nat()
                .map_or(all.len, |i| all.len.min(at_most(i)))
        };
        match op {
            LEN => count(all.len),
            COUNT => count(self.as_text(args[0]).chars().count()),
            CHAR_AT => Val::imm(Imm::Char, all.char_at(place(1)).unwrap_or('\0').into()),
            SLICE => {
                let from = (place(1)..=all.len)
                    .find(|&at| all.begins(at))
                    .unwrap_or(all.len);
                let to = (0..=place(2)).rfind(|&at| all.begins(at)).unwrap_or(0);
                self.slice(args[0], from, to)
            }
            _ => {
                let (s, t) = (self.as_text(args[0]), self.as_text(args[1]));
                match op {
                    APPEND => self.text((s + &t).as_bytes()),
                    _ => count(s.find(&t).unwrap_or(s.len() + 1)),
                }
            }
        }
    }

    /// The answer, if the arguments are known to be numerals and it costs next to nothing.
    #[inline(always)]
    pub(crate) fn answer_at_sight(&mut self, op: u8, d: DefId, args: Run) -> Option<Val> {
        if op >= LOG2 || cfg!(antt_plain_way) {
            return None;
        }
        let mut known = |v| self.at_hand(v).filter(|&v| self.short(v));
        let (x, y) = (known(args.get(0))?, known(args.get(1))?);
        match op {
            POW | SHL => {
                let n = narrow(op, self.as_narrow(x)?, self.as_narrow(y)?)?;
                self.answered(d);
                Some(self.of_narrow(n))
            }
            _ => Some(self.answer(op, d, &[x, y])),
        }
    }

    fn short(&self, v: Val) -> bool {
        v.tag() == Tag::Nat || v.tag() == Tag::Lit && self.header(v).len() <= SHORT
    }

    /// The answer at two numerals; at long ones it is remembered as a call.
    pub(crate) fn at_literals(&mut self, op: u8, d: DefId, lv: Lenv, x: Val, y: Val) -> Val {
        if self.short(x) && self.short(y) && !matches!(op, POW | SHL) {
            return self.answer(op, d, &[x, y]);
        }
        let from = self.sp;
        self.frame(lv, [x, y]);
        let call = self.call(d, lv, self.pushed(from));
        self.force(call)
    }

    /// The same, but that the quotient of a long numeral waits.
    pub(crate) fn quotient(&mut self, op: u8, d: DefId, lv: Lenv, x: Val, y: Val) -> Val {
        if self.short(x) {
            return self.at_literals(op, d, lv, x, y);
        }
        let args = self.raw([x, y]);
        self.call(d, lv, args)
    }

    /// The remainder, of such a quotient too; without it, if both divisors are powers of two.
    pub(crate) fn digits(&mut self, op: u8, d: DefId, lv: Lenv, x: Val, z: Val) -> Val {
        if x.waits()
            && self.cell(x) == Val::NONE
            && let [Some(a), Some(b)] = [self.part(x, 2), z].map(|v| log(self.limbs(v)))
        {
            assert!(self.kind(x) == Kind::Op && self.def_row(DefId(self.aux(x))).op == DIV);
            return self.bits_from(self.as_kind(self.part(x, 1), &[Kind::Big]), a, b);
        }
        let x = self.force(x);
        self.at_literals(op, d, lv, x, z)
    }

    /// (x / 2ᵃ) % 2ᵇ of the numeral with these limbs.
    fn bits_from(&mut self, limbs: Run, a: u64, b: u64) -> Val {
        let (bits, last) = (a % 64, at_most(b / 64));
        let rest = limbs.from(limbs.len().min(at_most(a / 64)));
        self.wide(rest.len().min(last + 1), |k| {
            let mask = if k == last { (1 << (b % 64)) - 1 } else { !0 };
            (limb(rest, k) >> bits | limb(rest, k + 1) << 1 << (63 - bits)) & mask
        })
    }

    /// A call of an operation: its answer at literals, else its body where that is open, else stuck.
    pub(crate) fn operate(&mut self, call: Val, mode: Mode) -> Next {
        self.meter.probe();
        self.tick();
        let (d, parts) = (DefId(self.aux(call)), self.parts(call));
        let row = self.def_row(d);
        let op = row.op;
        let (mut literals, mut known) = ([Val::NONE; 3], 0);
        while known < arity(op)
            && let Some(it) = self.literal(takes(op)[known], parts.get(1 + known))
        {
            literals[known] = it;
            known += 1;
        }
        if known == arity(op) {
            return done(self.answer(op, d, &literals));
        }
        let lv = Lenv::of(parts.get(0));
        if !self.unfolds(row, lv.held()) {
            return done(self.make(Kind::Rigid, Tag::Ne, d.0, call.flags() & SYM, parts.iter()));
        }
        let body = self.open_body(row, lv.held());
        self.beta(
            Env { top: self.sp, lv },
            body,
            Args::Values(parts.from(1)),
            mode,
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::globals::Globals;
    use crate::machine::Memory;

    /// SplitMix64.
    fn next(seed: &mut u64) -> u64 {
        *seed = seed.wrapping_add(0x9e37_79b9_7f4a_7c15);
        let z = (*seed ^ (*seed >> 30)).wrapping_mul(0xbf58_476d_1ce4_e5b9);
        let z = (z ^ (z >> 27)).wrapping_mul(0x94d0_49bb_1331_11eb);
        z ^ (z >> 31)
    }

    /// Of up to 40 limbs: noise, limbs of all ones or none, a power of two and its neighbors, a small number.
    fn number(seed: &mut u64) -> BigUint {
        let (shape, most) = (next(seed) % 6, [3, 18, 41][next(seed) as usize % 3]);
        let limbs = next(seed) % most;
        let mut of = |limb: &dyn Fn(u64) -> u64| {
            (0..limbs).fold(BigUint::ZERO, |n, _| (n << 64) + limb(next(seed)))
        };
        let n = match shape {
            0 | 1 => of(&|noise| noise),
            2 => of(&|noise| [0, u64::MAX, 1, 1 << 63][noise as usize % 4]),
            3 => return BigUint::from(next(seed) % 200),
            _ => (BigUint::from(1u8) << (next(seed) % (64 * limbs + 1))) + next(seed) % 3 - 1u8,
        };
        n >> (next(seed) % 2 * (next(seed) % 64))
    }

    #[test]
    fn parts_of_texts_agree_with_copies() {
        let (g, memory) = (Globals::new(1 << 20), Memory::new(1 << 22).expect("room"));
        let (mut m, mut seed) = (Machine::new(&g, &memory), 2);
        for _ in 0..500 {
            m.begin(u64::MAX, u64::MAX, 0);
            let some = ['a', 'b', '\0', 'é', '→', '𝕀'];
            let kinds = 1 + next(&mut seed) as usize % some.len();
            let chars = (0..next(&mut seed) % 200).map(|_| some[next(&mut seed) as usize % kinds]);
            let whole = String::from_iter(chars);
            let mut all = vec![(m.text(whole.as_bytes()), &whole[..])];
            for k in 0..12 {
                let (v, text) = all[k / 2];
                let [from, to] =
                    [8, 1].map(|part| next(&mut seed) as usize % (text.len() / part + 1));
                let (from, to) = (text.floor_char_boundary(from), text.len() - to / 8);
                let to = text.floor_char_boundary(to).max(from);
                all.push((m.slice(v, from, to), &text[from..to]));
            }
            for &(v, text) in &all {
                assert_eq!(m.as_text(v), text);
                for at in 0..=text.len() {
                    let wanted = text.get(at..).and_then(|rest| rest.chars().next());
                    assert_eq!(m.bytes(v).char_at(at), wanted, "{text} {at}");
                    assert_eq!(m.bytes(v).begins(at), text.is_char_boundary(at));
                }
                let (nat, places) = (|n: usize| Val::nat(n as u64), text.len() + 3);
                assert_eq!(m.on_a_text(LEN, &[v]), nat(text.len()));
                assert_eq!(m.on_a_text(COUNT, &[v]), nat(text.chars().count()));
                let [from, to] = [4, 1].map(|part| next(&mut seed) as usize % places / part);
                let one = text.get(from..).and_then(|rest| rest.chars().next());
                let one = Val::imm(Imm::Char, one.unwrap_or('\0').into());
                assert_eq!(m.on_a_text(CHAR_AT, &[v, nat(from)]), one);
                let part = text.ceil_char_boundary(from)..text.floor_char_boundary(to);
                let made = m.on_a_text(SLICE, &[v, nat(from), nat(to)]);
                assert_eq!(m.as_text(made), text.get(part).unwrap_or(""));
                let copy = m.text(text.as_bytes());
                assert!(m.same_literal(v, copy) && m.same_literal(copy, v));
                for &(w, other) in &all {
                    assert_eq!(m.order_of_texts(v, w), text.cmp(other), "{text} {other}");
                    assert_eq!(m.same_literal(v, w), text == other);
                    let found = text.find(other).unwrap_or(text.len() + 1);
                    assert_eq!(m.on_a_text(FIND, &[v, w]), nat(found));
                    let both = m.on_a_text(APPEND, &[v, w]);
                    assert_eq!(m.as_text(both), format!("{text}{other}"));
                }
            }
        }
    }

    #[test]
    fn the_limbs_agree_with_the_library() {
        let (g, memory) = (Globals::new(1 << 20), Memory::new(1 << 22).expect("room"));
        let (mut m, mut seed) = (Machine::new(&g, &memory), 1);
        for pair in 0..200_000 {
            if pair % 1000 == 0 {
                m.begin(u64::MAX, u64::MAX, 0);
            }
            let (a, b) = (number(&mut seed), number(&mut seed));
            let (x, y, zero) = (m.of_wide(&a), m.of_wide(&b), BigUint::ZERO);
            assert_eq!(m.order(x, y), a.cmp(&b), "{a} {b}");
            let [from, many] = [0; 2].map(|_| (next(&mut seed) % 2700) >> (next(&mut seed) % 6));
            let right = m.of_wide(&((&a >> from) % (BigUint::from(1u8) << many)));
            let limbs = m.limbs(x);
            let answer = m.bits_from(limbs, from, many);
            assert!(m.same_literal(answer, right), "{a} {from} {many}");
            let by = u32::try_from(&b).ok().filter(|&k| k < 200);
            let all = [
                (ADD, Some(&a + &b)),
                (MUL, Some(&a * &b)),
                (SUB, Some(if a > b { &a - &b } else { zero.clone() })),
                (DIV, Some(if b > zero { &a / &b } else { zero.clone() })),
                (MOD, Some(if b > zero { &a % &b } else { a.clone() })),
                (MIN, Some((&a).min(&b).clone())),
                (MAX, Some((&a).max(&b).clone())),
                (AND, Some(&a & &b)),
                (OR, Some(&a | &b)),
                (XOR, Some(&a ^ &b)),
                (LOG2, Some(a.bits().saturating_sub(1).into())),
                (SHL, by.map(|k| &a << k)),
                (
                    SHR,
                    Some(u32::try_from(&b).map_or(zero.clone(), |k| &a >> k)),
                ),
                (POW, by.filter(|_| a.bits() < 130).map(|k| a.pow(k))),
            ];
            for (op, right) in all {
                let Some(right) = right else { continue };
                let y = if op == LOG2 { Val::nat(0) } else { y };
                let (answer, right) = (m.arithmetic(op, x, y), m.of_wide(&right));
                let name = NAMES[usize::from(op) - 1];
                assert!(m.same_literal(answer, right), "{name} {a} {b}");
            }
        }
    }
}

// Focused representation witnesses: give the machine already-computed
// constructor chains, never evaluate dummy declaration ids. Full real typed
// corpus and the optional at-once audit remain separate semantic evidence.
#[cfg(all(test, not(antt_lower_at_once), not(antt_plain_way)))]
mod closed_literal_tail_tests {
    use super::*;
    use crate::globals::Globals;
    use crate::machine::Memory;

    fn chain(m: &mut Machine, salt: u64, context_at: Option<usize>) -> (Val, Vec<Val>) {
        let mut tail = Val::nat(0);
        let mut makers = vec![];
        for k in 0..32 {
            let flags = if context_at == Some(k) { SYM } else { 0 };
            let maker = m.make(Kind::Elim, Tag::Flex, 0, flags, [tail, Val::nat(salt)]);
            m.set_cell(maker, tail);
            makers.push(maker);
            // Keep the genuine unfolded representation so literal's existing
            // traversal has successors to normalize.
            tail = m.mk(Kind::Con, m.zero.0 + 1, [maker]);
        }
        (tail, makers)
    }

    #[test]
    fn exact_normalized_closed_nat_tail_is_shared_without_new_forcing() {
        let (g, mem) = (Globals::new(1 << 20), Memory::new(1 << 19).expect("room"));
        let mut m = Machine::new(&g, &mem);
        m.begin(u64::MAX, u64::MAX, 0);
        m.zero = ConId(41); // synthetic bound-constructor representation witness
        let (root, makers) = chain(&mut m, 71, None);
        assert_eq!(m.cell(makers[23]).tag(), Tag::Con);
        assert_eq!(m.literal(Extension::Nat, root), Some(Val::nat(32)));
        for (k, &maker) in makers.iter().enumerate() {
            assert_eq!(m.cell(maker), Val::nat(k as u64), "already computed tail {k}");
        }
        let f = m.raw([makers[23]]);
        assert_eq!(m.con(ConId(42), f), Val::nat(24));

        let (root, makers) = chain(&mut m, 72, Some(23));
        let before = m.cell(makers[23]);
        assert_eq!(before.tag(), Tag::Con);
        assert_eq!(m.literal(Extension::Nat, root), Some(Val::nat(32)));
        assert_eq!(m.cell(makers[23]), before, "context-bearing maker retained");

        let pending = m.mk(Kind::Elim, 0, [Val::nat(1), Val::nat(73)]);
        let f = m.raw([pending]);
        let made = m.con(ConId(42), f);
        assert_eq!(m.part(made, 0), pending);
        assert_eq!(m.cell(pending), Val::NONE, "no new forcing");
        m.share_closed_nat_segment(made, 1, 1);
        assert_eq!(m.cell(pending), Val::NONE, "replay cannot force");

        let known = m.mk(Kind::Elim, 0, [Val::nat(1), Val::nat(77)]);
        m.set_cell(known, Val::nat(3));
        let inconsistent = m.mk(Kind::Con, 42, [known]);
        m.share_closed_nat_segment(inconsistent, 9, 1);
        assert_eq!(m.cell(known), Val::nat(3), "inconsistent cached immediate cannot be rewritten");

        // Replaying one original constructor can never reach a cached
        // suffix that the original traversal did not actually traverse.
        let (root, makers) = chain(&mut m, 78, None);
        let before = m.cell(makers[30]);
        m.share_closed_nat_segment(root, 32, 1);
        assert_eq!(m.cell(makers[31]), Val::nat(31));
        assert_eq!(m.cell(makers[30]), before, "replay stops at original traversal count");

        let max = m.mk(Kind::Elim, 0, [Val::nat(1), Val::nat(74)]);
        m.set_cell(max, Val::nat(Val::MAX_NAT));
        let f = m.raw([max]);
        let wide = m.con(ConId(42), f);
        assert_eq!(m.part(wide, 0), max, "do not wrap immediate overflow");

        let owned = m.make(Kind::Elim, Tag::Flex, 0, OPEN, [Val::nat(1), Val::nat(75)]);
        m.set_cell(owned, Val::nat(6));
        let f = m.raw([owned]);
        let open = m.con(ConId(42), f);
        assert_eq!(m.part(open, 0), owned);

        let call = m.mk(Kind::Call, 1, [Val::nat(1), Val::nat(76)]);
        m.set_cell(call, Val::nat(6));
        let f = m.raw([call]);
        let other = m.con(ConId(42), f);
        assert_eq!(m.part(other, 0), call, "other result caches unchanged");
    }
}
