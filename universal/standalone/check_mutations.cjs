// 070. Reproduce the original observation boundaries and seek final-output witnesses.
'use strict';
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const {corpus, compile, interpret} = require('../research/009-wasm-differential.cjs');
const edge = [0,1,2,31,32,63,64,127,255,65535,0x7fffffff,0x80000000,0xfffffffe,0xffffffff];
const grid = edge.flatMap(a => edge.map(b => [a,b]));
const inputs = createHash('sha256');
const extra = [];
for (let i=0; i<32; i++) {
  const bit = 2**i;
  for (const a of [bit, ~bit>>>0, (bit-1)>>>0, (bit+1)>>>0]) {
    for (const b of [0,1,2,3,7,15,16,29,30,31,a,~a>>>0,0x55555555,0xaaaaaaaa]) {
      extra.push([a,b],[b,a]);
    }
  }
}
let seed = 70;
function next() {
  seed ^= seed<<13;
  seed ^= seed>>>17;
  seed ^= seed<<5;
  return seed>>>0;
}
for (let i=0; i<4096; i++) extra.push([next(),next()]);

function witness(code, mutant, pairs) {
  const f = compile(code), g = compile(mutant);
  for (const [a,b] of pairs) {
    const original = f(a,b)>>>0, changed = g(a,b)>>>0;
    if (original === changed) continue;
    assert.equal(BigInt(original), interpret(code,[a,b]));
    assert.equal(BigInt(changed), interpret(mutant,[a,b]));
    return {a,b,original,changed};
  }
}

const groups = {random:0,gridOnly:0,prefixOnly:0,equivalent:0};
const found = [], unresolved = [];
for (const {id,code,mutant,pairs} of corpus()) {
  inputs.update(JSON.stringify([id,code,mutant,pairs])+'\n');
  if (witness(code,mutant,pairs)) groups.random++;
  else if (witness(code,mutant,grid)) groups.gridOnly++;
  else if (witness(code.slice(0,5),mutant.slice(0,5),grid)) {
    groups.prefixOnly++;
    const result = witness(code,mutant,extra);
    if (result) found.push({id,...result});
    else unresolved.push(id);
  } else {
    // The identical local is both operands of AND in one and OR in the other.
    assert.equal(code[1],code[3]);
    assert.equal(code[4],0x71);
    assert.equal(mutant[4],0x72);
    assert.deepEqual(code.slice(5),mutant.slice(5));
    groups.equivalent++;
  }
}
assert.deepEqual(groups,{random:657,gridOnly:1,prefixOnly:290,equivalent:52});
const digest = inputs.digest('hex');
const witnesses = createHash('sha256').update(JSON.stringify(found)).digest('hex');
assert.equal(digest,'ff6b1eb12899e151cfe0eb7749e2da98682b53e19f8ce36b7cfe38ae76e998c9');
assert.equal(witnesses,'2d87bb6a3d9e1fe1cab2da0d7693a036f105e65495775163bb1ec801caffac8f');
assert.deepEqual([found.length,unresolved.length],[36,254]);
console.log(JSON.stringify({inputs:digest,groups,extraPerProgram:extra.length,
  additional:found.length,unresolved:unresolved.length,
  witnesses,
  example:found[0]},null,2));
