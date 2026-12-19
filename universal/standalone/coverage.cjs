// 073. Execute only the pinned Wasm fragments, with fixed-size little-endian records.
'use strict';
const assert = require('node:assert/strict');
const {createHash} = require('node:crypto');
const images = require('../evidence/064-065-images.json');
const saved = require('../evidence/073-images.json');
const pins = {
  'scalar.wasm': [17317350031, '2fd86a5e51d82fdedac17cfb30d10d92615e273e24533debb9baa6ee01e9e64f'],
  'division.wasm': [17317997442, 'e1f0dd83692fc6572f497f23633ebbf37627438be22e76b25c76a442a0d6bfa4'],
  '033/module.wasm': [17305826776, 'b870f737a72afa6dbc0846eee12c596073351759d49d19feadc6a7a6cbc6639e'],
  '036/simd.wasm': [17305826776, '10492ce462a078b35998f2795794a5d6f2623819fdb4a8c71cfbb41c85cbd942'],
};
const name = process.argv[2];
assert(Object.hasOwn(pins, name));
const image = images[name] ?? saved[name];
const bytes = Buffer.from(image.parts[0], 'base64');
assert.equal(image.artifact, pins[name][0]);
assert.equal(createHash('sha256').update(bytes).digest('hex'), pins[name][1]);
const mod = new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports;
const data = require('node:fs').readFileSync(0);
let out;
if (name === 'division.wasm') {
  assert.equal(data.length, 32*2148*24);
  out = Buffer.alloc(data.length/24*16);
  for (let p=0, q=0; p<data.length; p+=24, q+=16) {
    const flag = data.readBigUInt64LE(p+16);
    assert(flag <= 31n);
    const result = mod.evaluate(data.readBigUInt64LE(p), data.readBigUInt64LE(p+8), Number(flag));
    out.writeBigUInt64LE(BigInt(mod.defined_result()),q);
    out.writeBigUInt64LE(BigInt.asUintN(64,result),q+8);
  }
} else if (name === '033/module.wasm') {
  const mem = Buffer.from(mod.mem.buffer);
  assert.equal(data.length, mem.length);
  data.copy(mem);
  for (let p=0; p<data.length; p+=32) {
    const old = mod.cas(p, mem.readUInt32LE(p+4), mem.readUInt32LE(p+8));
    mem.writeInt32LE(old,p+16);
    mem.writeUInt32LE(mem.readUInt32LE(p),p+24);
    mem.writeInt32LE(mod.add(p,mem.readUInt32LE(p+12)),p+20);
  }
  out = mem;
} else {
  assert.equal(data.length, 65536*8);
  out = Buffer.alloc(data.length/2);
  if (name === 'scalar.wasm') {
    for (let p=0; p<data.length; p+=8)
      out.writeInt32LE(mod.f(data.readUInt32LE(p), data.readUInt32LE(p+4)),p/2);
  } else {
    const mem = Buffer.from(mod.m.buffer);
    for (let p=0; p<data.length; p+=32) {
      for (let i=0; i<4; i++) {
        mem.writeUInt32LE(data.readUInt32LE(p+8*i),4*i);
        mem.writeUInt32LE(data.readUInt32LE(p+8*i+4),16+4*i);
      }
      mod.f();
      mem.copy(out,p/2,32,48);
    }
  }
}
process.stdout.write(out);
