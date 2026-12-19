'use strict';
const assert = require('node:assert/strict');
const {corpus,compile,interpret} = require('./009-wasm-differential.cjs');

const edges = [0,1,2,31,32,63,64,127,255,65535,0x7fffffff,0x80000000,0xfffffffe,0xffffffff];
function comparison(code, mutant) {
  const f = compile(code), g = compile(mutant);
  return (a,b) => {
    const expected = interpret(code,[a,b]);
    assert.equal(BigInt(f(a,b)>>>0),expected);
    return BigInt(g(a,b)>>>0) !== expected;
  };
}

let tests=0, extra=0, randomDetected=0, boundaryDetected=0, prefixDetected=0;
for (const {code,mutant,pairs} of corpus()) {
  const full = comparison(code,mutant);
  const first = comparison(code.slice(0,5),mutant.slice(0,5));
  let found=false, prefix=false;
  for (const [a,b] of pairs) {
    if (full(a,b)) found=true;
    tests++;
  }
  if (found) randomDetected++;
  // Never short-circuit the corpus after a detection.
  for (const a of edges) for (const b of edges) {
    if (full(a,b)) found=true;
    if (first(a,b)) prefix=true;
    extra+=2;
  }
  if (found) boundaryDetected++;
  if (prefix || found) prefixDetected++;
}
// These are cumulative. A different intermediate value can be masked by the suffix.
assert.deepEqual([tests,extra,randomDetected,boundaryDetected,prefixDetected],
                 [64000,392000,657,658,948]);
console.log({tests,extra,randomDetected,boundaryDetected,prefixDetected});
