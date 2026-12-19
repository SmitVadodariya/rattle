// 077. Conservative output-difference masks for the exact 009 straight-line grammar.
'use strict';
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {corpus, compile, interpret} = require('../research/009-wasm-differential.cjs');
const ADD=106, SUB=107, MUL=108, AND=113, OR=114, XOR=115, SHL=116, SHR_S=117, SHR_U=118;
const ops = [ADD,SUB,MUL,AND,OR,XOR,SHL,SHR_S,SHR_U];
const local = n => n === 0 || n === 1;
const bitwise = n => n === AND || n === OR || n === XOR;

function parse(code,mutant) {
  assert(code.length >= 5 && (code.length-2)%3 === 0 && code[0] === 32 && local(code[1]));
  const suffix = [];
  for (let p=2; p<code.length; p+=3) {
    const reg = code[p+1], op = code[p+2];
    assert(code[p] === 32 && local(reg) && ops.includes(op));
    if (p>2) suffix.push({reg,op});
  }
  const expected = code.slice();
  expected[4] = ops[(ops.indexOf(code[4])+1)%ops.length];
  assert.deepEqual(mutant,expected);
  return suffix;
}

// Produce a second conservative transfer sequence. This is not replacement bytecode.
function simplify(suffix) {
  const steps = [];
  for (const step of suffix) {
    const last = steps.at(-1);
    if (last && last.reg === step.reg &&
        ((step.op === ADD && last.op === SUB) || (step.op === SUB && last.op === ADD))) {
      steps.pop();
    } else steps.push(step);
  }
  const output = [];
  // covered[k] describes every position where local k has a one. Unknown is null.
  let covered = [null,null];
  for (let i=0; i<steps.length; i++) {
    const {reg,op} = steps[i];
    if (op >= SHL) {
      let j = i+1;
      while (j < steps.length && bitwise(steps[j].op)) j++;
      const end = steps[j];
      // Opposite shifts by the same count can only retain differences in their
      // original positions. Signed right shift is safe only as the first shift.
      if (end && end.reg === reg &&
          ((op === SHL && end.op === SHR_U) || (op !== SHL && end.op === SHL))) {
        covered = [null,null];
        i = j;
        continue;
      }
    }
    const other = reg^1;
    if (op === AND) {
      if (covered[other] === 1) covered[other] = null;
    } else if (op === OR) {
      covered[reg] = 1;
      if (covered[other] === 0) covered[other] = null;
    } else if (op === XOR || (op === ADD && covered[reg] === 0) ||
               (op === SUB && covered[reg] === 1)) {
      // Disjoint addition has no carries. Subtracting a subset has no borrows.
      if (covered[reg] !== null) covered[reg] ^= 1;
      covered[other] = null;
      output.push({reg,op:XOR});
      continue;
    } else covered = [null,null];
    output.push(steps[i]);
  }
  return output;
}

function bound(code,low,steps) {
  // Index i = a_j + 2*b_j. Above bit 4 all four cases remain possible.
  const allowed = [0,1,2,3].map(i =>
    ~31 | ((i&1 ? low[0] : ~low[0]) & (i&2 ? low[1] : ~low[1])));
  const left = code[1], right = code[3], shift = low[right];
  const d = allowed.map((bits,i) => {
    const x = (i>>left)&1, y = (i>>right)&1;
    if (code[4] === AND) return x === y ? 0 : bits; // AND vs OR
    if (code[4] === OR) return x && y ? bits : 0; // OR vs XOR
    if (code[4] === SHR_S) return shift ? bits & (-1 << (32-shift)) : 0;
    return bits;
  });
  let mask = d[0] | d[1] | d[2] | d[3];
  for (const {reg,op} of steps) {
    if (!mask) break;
    const n = low[reg];
    if (op === AND || op === OR) {
      for (let i=0; i<4; i++) {
        if (((i>>reg)&1) === (op === AND ? 0 : 1)) d[i] = 0;
      }
      mask = d[0] | d[1] | d[2] | d[3];
      continue;
    }
    if (op === XOR || (op >= SHL && !n)) continue;
    // Preserve agreement below the first possible difference. Multiplication
    // by a multiple of 2^k preserves at least k more low bits of agreement.
    switch (op) {
      case MUL:
        mask = Math.imul(mask & -mask,n || 32);
        mask |= -mask;
        break;
      case ADD: case SUB: mask |= -mask; break;
      case SHL: mask <<= n; break;
      case SHR_S: mask >>= n; break;
      case SHR_U: mask >>>= n; break;
      default: throw Error('unsupported operation');
    }
    // A carry or shift can move a difference between local-bit classes.
    for (let i=0; i<4; i++) d[i] = mask & allowed[i];
  }
  return mask;
}

function controls() {
  const base = [32,0,32,1,AND], changed = [32,0,32,1,OR];
  for (const [a,b] of [[base,base], [base.slice(0,4),changed],
       [[32,2,...base.slice(2)],changed], [[...base,32,0,0],changed],
       [[...base,32,1,OR],[...changed,32,1,XOR]]]) {
    assert.throws(() => parse(a,b),assert.AssertionError);
  }
  // A final signed right shift can spread a sign difference to lower positions.
  const signed = [{reg:1,op:SHL},{reg:1,op:SHR_S}];
  assert.deepEqual(simplify(signed),signed);
  assert.equal(bound(base,[0,1],signed)>>>31,1);
  assert.equal(bound(base,[0,1],[{reg:1,op:OR},{reg:1,op:AND}]),0);
  assert.equal(bound(base,[1,0],[{reg:1,op:ADD}]),-1);
}

function review() {
  controls();
  const inputs = createHash('sha256');
  const witnesses = [], idempotent = [], masked = [];
  let seed = 77, comparisons = 0;
  function next() {
    seed ^= seed<<13;
    seed ^= seed>>>17;
    seed ^= seed<<5;
    return seed>>>0;
  }
  for (const {id,code,mutant,pairs} of corpus()) {
    inputs.update(JSON.stringify([id,code,mutant,pairs])+'\n');
    const raw = parse(code,mutant), folded = simplify(raw);
    const f = compile(code), g = compile(mutant);
    let union = 0, example;
    for (let a=0; a<32; a++) for (let b=0; b<32; b++) {
      const low = [a,b];
      const mask = bound(code,low,raw) & bound(code,low,folded);
      union |= mask;
      for (let i=0; i<64; i++) {
        const x = ((next() & ~31) | a)>>>0, y = ((next() & ~31) | b)>>>0;
        const original = f(x,y)>>>0, changed = g(x,y)>>>0;
        const difference = original ^ changed;
        if (difference & ~mask) throw Error('mask missed a difference in '+id);
        if (difference && !example) {
          assert.equal(interpret(code,[x,y]),BigInt(original));
          assert.equal(interpret(mutant,[x,y]),BigInt(changed));
          example = [id,x,y,original,changed];
        }
        comparisons++;
      }
    }
    if (union) {
      assert(example,'unresolved mutation '+id);
      witnesses.push(example);
    } else if (code[4] === AND && code[1] === code[3]) {
      idempotent.push(id);
    } else {
      const original = code.slice(0,5), changed = mutant.slice(0,5);
      const edge = [0,1,2,31,32,63,64,127,255,65535,0x7fffffff,0x80000000,0xfffffffe,0xffffffff];
      assert(edge.some(x => edge.some(y => interpret(original,[x,y]) !== interpret(changed,[x,y]))));
      masked.push(id);
    }
  }
  const digest = inputs.digest('hex');
  assert.equal(digest,'ff6b1eb12899e151cfe0eb7749e2da98682b53e19f8ce36b7cfe38ae76e998c9');
  assert.deepEqual([comparisons,witnesses.length,idempotent.length,masked.length],
                   [65536000,694,52,254]);
  return {inputs:digest,comparisons,idempotent,masked,
          columns:['id','a','b','original','changed'],witnesses};
}

const result = review();
if (process.argv[2] === '--emit') console.log(JSON.stringify(result));
else {
  assert.deepEqual(result,require('../evidence/077-witnesses.json'));
  console.log(result.comparisons,'Wasm comparisons, 694 concrete witnesses, 52 idempotent, 254 masked');
}
