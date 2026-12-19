'use strict';
const fs = require('node:fs');
const assert = require('node:assert/strict');
const bytes = fs.readFileSync('division.wasm');
const moduleObject = new WebAssembly.Module(bytes);
assert.deepEqual(WebAssembly.Module.imports(moduleObject), []);
const {evaluate,defined_result} = new WebAssembly.Instance(moduleObject).exports;
const input = fs.readFileSync('pairs.bin');
assert.equal(input.length%24,0);
const output = Buffer.alloc(input.length/24*16);
for (let p=0,q=0;p<input.length;p+=24,q+=16) {
  const v=evaluate(input.readBigInt64LE(p),input.readBigInt64LE(p+8),input.readUInt32LE(p+16));
  output.writeBigUInt64LE(BigInt(defined_result()),q);
  output.writeBigInt64LE(v,q+8);
}
fs.writeFileSync('wasm.bin',output);
