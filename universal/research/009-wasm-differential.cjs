'use strict';
const assert = require('node:assert/strict');
const U = x => BigInt.asUintN(32, x), S = x => BigInt.asIntN(32, x);
const ops = {
  106: (a,b) => a+b, 107: (a,b) => a-b, 108: (a,b) => a*b,
  113: (a,b) => a&b, 114: (a,b) => a|b, 115: (a,b) => a^b,
  116: (a,b) => a<<(b%32n), 117: (a,b) => S(a)>>(b%32n), 118: (a,b) => a>>(b%32n),
};
const keys = Object.keys(ops).map(Number);

function interpret(code, args) {
  const stack = [];
  for (let i=0; i<code.length; i++) {
    const op = code[i];
    if (op === 32) {
      const index = code[++i];
      if (index !== 0 && index !== 1) throw Error('invalid local');
      stack.push(U(BigInt(args[index])));
    } else {
      if (!Number.isInteger(op) || !Object.hasOwn(ops,op) || stack.length < 2)
        throw Error('unsupported or invalid instruction');
      const b = stack.pop(), a = stack.pop();
      stack.push(U(ops[op](a,b)));
    }
  }
  if (stack.length !== 1) throw Error('invalid result stack');
  return stack[0];
}

function leb(n) {
  const bytes = [];
  do {
    const v = n%128;
    n = Math.floor(n/128);
    bytes.push(v+(n ? 128 : 0));
  } while (n);
  return bytes;
}
const section = (id,b) => [id,...leb(b.length),...b];
function compile(code) {
  const body = [0,...code,11];
  const binary = Uint8Array.from([0,97,115,109,1,0,0,0,
    ...section(1,[1,96,2,127,127,1,127]), ...section(3,[1,0]),
    ...section(7,[1,1,102,0,0]), ...section(10,[1,...leb(body.length),...body])]);
  return new WebAssembly.Instance(new WebAssembly.Module(binary)).exports.f;
}

// Generate the same ordered programs and test vectors for 009 and 010.
// Keep 011 as an independent implementation of the original experiment.
function* corpus() {
  let seed = 0x12345678;
  function rand() {
    seed ^= seed<<13;
    seed ^= seed>>>17;
    seed ^= seed<<5;
    return seed>>>0;
  }
  for (let id=0; id<1000; id++) {
    const code = [32,rand()%2];
    for (let j=0,n=1+rand()%40; j<n; j++) code.push(32,rand()%2,keys[rand()%keys.length]);
    const mutant = code.slice();
    mutant[4] = keys[(keys.indexOf(mutant[4])+1)%keys.length];
    const pairs = Array.from({length:64}, () => [rand(),rand()]);
    yield {id,code,mutant,pairs};
  }
}

module.exports = {corpus,compile,interpret};
if (require.main === module) {
  let tests=0, mutants=0, detected=0;
  for (const {code,mutant,pairs} of corpus()) {
    const f = compile(code), g = compile(mutant);
    let found = false;
    for (const [a,b] of pairs) {
      const expected = interpret(code,[a,b]);
      assert.equal(BigInt(f(a,b)>>>0),expected);
      if (BigInt(g(a,b)>>>0) !== expected) found=true;
      tests++;
    }
    mutants++;
    if (found) detected++;
  }
  for (const bad of [[255],[106],[32,2],[32,0,32,1]]) assert.throws(() => interpret(bad,[1,2]));
  assert.deepEqual([tests,mutants,detected],[64000,1000,657]);
  console.log(JSON.stringify({tests,programs:1000,mutants,detected,invalidRejected:4}));
}
