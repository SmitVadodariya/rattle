// 068. Exercise the 060 three-plane representation over sequences of copies.
// The range checks and the three memory.copy operations all execute inside Wasm.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const hash = x => crypto.createHash('sha256').update(x).digest('hex');
const source = path.join(__dirname, '../../rattle/logic/semantics/language/src/Bytes.antt');
assert.equal(hash(fs.readFileSync(source)), '3e3e5ddf33f4cbb372418d627a952cb63cec1127f5c934cd1c967f4036439e5d');
const size = 16;
const planes = [0,size,2*size];

function fixture(fault = '') {
  const get = i => [0x20,i];
  const k = n => [0x41,n]; // all constants are in [0,32]
  const body = [0];
  // Reject unsigned n > size or either address > size - n. Summing in i32
  // instead would turn (-1, 1) into a seemingly valid zero endpoint.
  body.push(...get(2), ...k(size), 0x4b);
  for (const i of [0,1]) {
    if (fault === 'skip'+i) continue;
    body.push(...get(i), ...k(size), ...get(2), 0x6b, 0x4b, 0x72);
  }
  body.push(0x04,0x40,0x00,0x0b); // if invalid, unreachable
  for (const base of planes) {
    if (fault === 'omit'+base) continue;
    for (const i of [0,1]) body.push(...get(i), ...k(base), 0x6a);
    body.push(...get(2),0xfc,10,0,0);
  }
  body.push(0x0b);
  assert(body.length < 126);
  const bytes = Buffer.from([0,97,115,109,1,0,0,0, 1,7,1,96,3,127,127,127,0,
    3,2,1,0, 5,4,1,1,1,2, 7,9,2,1,109,2,0,1,99,0,0,
    10,body.length+2,1,body.length,...body]);
  const {m,c} = new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
  return {m,c,sha:hash(bytes)};
}

function encode(cells) {
  return Buffer.from([0,1,2].flatMap(field => cells.map(cell => cell[field])));
}

function exercise(machine) {
  const {m,c} = machine;
  let bytes = Buffer.from(m.buffer);
  let cells;
  const reset = state => {
    cells = Array.from({length:size}, (_,i) => {
      const kind = i < 4 ? (state >> (2*i)) & 3 : (i+state) % 4;
      // Uninitialized, initialized without provenance, block 1, block 2.
      return [(i*41+state)&255, Math.max(0,kind-1), Number(kind !== 0)];
    });
    encode(cells).copy(bytes);
  };
  let copies = 0, traps = 0;
  const trace = crypto.createHash('sha256');
  function move(dst,src,n) {
    // Slice from the old structured state first, even for overlap.
    const before = cells.slice(src,src+n);
    cells.splice(dst,n,...before);
    c(dst,src,n);
    const actual = bytes.subarray(0,3*size);
    assert.deepEqual(actual,encode(cells));
    trace.update(actual);
    copies++;
  }
  function reject(dst,src,n) {
    const snapshot = Buffer.from(bytes);
    assert.throws(() => c(dst,src,n),WebAssembly.RuntimeError);
    assert.deepEqual(bytes,snapshot);
    traps++;
  }

  for (let mask=0; mask<256; mask++) {
    for (let n=0; n<=4; n++) for (let d=0; d+n<=4; d++) for (let s=0; s+n<=4; s++) {
      reset(mask);
      move(d,s,n);
      move(4,0,4);
      move(2,4,4);
    }
  }
  // Every slot starts with a distinct data byte. Use a long history without
  // resetting the shadow state, interleaving fresh writes and invalid calls.
  let seed = 68;
  function pick(limit) {
    seed = (Math.imul(seed,1664525)+1013904223)>>>0;
    return (seed>>>8)%limit;
  }
  reset(17);
  for (let i=0; i<4096; i++) {
    const at = pick(size), init = pick(2);
    cells[at] = [pick(256), init ? pick(3) : 0, init];
    planes.forEach((base,j) => { bytes[base+at] = cells[at][j]; });
    const n = pick(size+1);
    move(pick(size-n+1),pick(size-n+1),n);
    if (i%128 === 0) {
      reject(size,0,1);
      reject(0,size,1);
      reject(-1,0,1);
      reject(0,-1,1);
      reject(0,0,-1);
      reject(0,0,size+1);
    }
    if (i === 2047) {
      const old = Buffer.from(bytes);
      assert.equal(m.grow(1),1);
      bytes = Buffer.from(m.buffer);
      assert.deepEqual(bytes.subarray(0,old.length),old);
      assert(bytes.subarray(old.length).every(n => n === 0));
      assert.throws(() => m.grow(1),RangeError);
      assert.deepEqual(bytes.subarray(0,3*size),encode(cells));
    }
  }
  move(size,size,0);
  assert(bytes.subarray(3*size).every(n => n === 0));
  return {copies,traps,trace:trace.digest('hex')};
}

const good = fixture();
const result = exercise(good);
const controls = ['omit0','omit16','omit32','skip0','skip1'];
for (const name of controls) {
  const mutant = fixture(name);
  assert.throws(() => exercise(mutant),assert.AssertionError);
}
assert.equal(result.copies,256*55*3+4096+1);
assert.equal(result.traps,192);
console.log(JSON.stringify({...result,controls:controls.length,module:good.sha}));
