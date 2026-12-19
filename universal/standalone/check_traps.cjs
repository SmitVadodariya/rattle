// 065. Compare direct Wasm operators and guarded instruction sequences with 059.
'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const crypto = require('node:crypto');
const images = require('../evidence/064-065-images.json');
const hash = bytes => crypto.createHash('sha256').update(bytes).digest('hex');
const source = path.join(__dirname, '../../rattle/logic/semantics/language/src/Operators.antt');
assert.equal(hash(fs.readFileSync(source)), '36e278af4b7dbe282fa6d891505aa9603c00d98891c8daa276262ca1471309bb');
const image = images['division.wasm'];
assert.equal(image.artifact, 17317997442);
const saved = Buffer.from(image.parts[0], 'base64');
assert.equal(hash(saved), 'e1f0dd83692fc6572f497f23633ebbf37627438be22e76b25c76a442a0d6bfa4');
assert.equal(image.sha256, hash(saved));
const archived = new WebAssembly.Instance(new WebAssembly.Module(saved)).exports;
const emitted = crypto.createHash('sha256');

function signedLeb(n) {
  const bytes = [];
  for (;;) {
    const low = Number(n & 127n);
    n >>= 7n;
    if (n === (low & 64 ? -1n : 0n)) return [...bytes, low];
    bytes.push(low | 128);
  }
}

function build(flags, raw = false, omit = '') {
  const wide = flags & 1, signed = flags & 2, rem = flags & 4, mode = flags >> 3;
  const type = wide ? 0x7e : 0x7f;
  const high = 1n << (wide ? 63n : 31n);
  const literal = n => [wide ? 0x42 : 0x41, ...signedLeb(n)];
  const x = [0x20, 0], y = [0x20, 1];
  const eq = wide ? 0x51 : 0x46;
  const op = (wide ? 0x7f : 0x6d) + (signed ? 0 : 1) + (rem ? 2 : 0);
  const body = [0]; // no locals
  function guard(test, present, value) {
    // if (test) return (present, value)
    body.push(...test, 0x04, 0x40, 0x41, present, ...literal(value), 0x0f, 0x0b);
  }
  if (!raw) {
    if (mode === 3 && omit !== 'mode') guard([0x41, 1], 0, 0n);
    if (omit !== 'zero') guard([...y, eq - 1], 0, 0n); // eqz
    if (signed && omit !== 'overflow') {
      const test = [...x, ...literal(-high), eq, ...y, ...literal(-1n), eq, 0x71];
      const special = rem || mode === 0 ? 0n : mode === 1 ? -high : high-1n;
      guard(test, Number(mode !== 0), special);
    }
    body.push(0x41, 1);
  }
  body.push(...x, ...y, op, 0x0b);
  const block = bytes => {
    assert(bytes.length < 128);
    return [bytes.length, ...bytes];
  };
  const results = raw ? [1, type] : [2, 0x7f, type];
  const bytes = Buffer.from([0,97,115,109,1,0,0,0,
    1,...block([1,0x60,2,type,type,...results]), 3,2,1,0,
    7,5,1,1,102,0,0, 10,...block([1,...block(body)])]);
  const fn = new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports.f;
  if (!omit) emitted.update(bytes);
  return (a,b) => wide ? fn(a,b) : fn(Number(BigInt.asIntN(32,a)), Number(BigInt.asIntN(32,b)));
}

function expected(a, b, width, mode, rem) {
  if (!b || mode === 3) return [0,0n];
  const q = a/b;
  const max = (1n << BigInt(width-1))-1n;
  const overflow = a < 0n && b < 0n && q > max;
  if (overflow && mode === 0) return [0,0n];
  return [1, BigInt.asUintN(width, rem ? a%b : overflow && mode === 2 ? max : q)];
}

let seed = 0x531n;
function next() {
  seed = BigInt.asUintN(64, seed * 6364136223846793005n + 1442695040888963407n);
  return seed;
}
function* pairs(m) {
  const edge = [0n,1n,2n,3n,m/2n-1n,m/2n,m/2n+1n,m-3n,m-2n,m-1n];
  for (const a of edge) for (const b of edge) yield [a,b];
  for (let i=0; i<2048; i++) yield [next(),next()];
}

const stream = crypto.createHash('sha256');
const inputs = crypto.createHash('sha256');
let rows = 0, defined = 0, zeroTraps = 0, overflowTraps = 0, rawMismatches = 0;
for (let f=0; f<32; f++) {
  const width = f & 1 ? 64 : 32, signed = f & 2, rem = f & 4;
  const decode = n => (signed ? BigInt.asIntN : BigInt.asUintN)(width,n);
  const guarded = build(f), raw = build(f,true);
  for (const [x,y] of pairs(1n << BigInt(width))) {
    const a = decode(x), b = decode(y);
    const want = expected(a,b,width,f>>3,rem);
    const [status,v] = guarded(x,y);
    const actual = [status,BigInt.asUintN(width,BigInt(v))];
    assert.deepEqual(actual,want);
    const old = archived.evaluate(x,y,f);
    assert.deepEqual([archived.defined_result(),BigInt.asUintN(64,old)],want);
    const input = Buffer.alloc(24), result = Buffer.alloc(16);
    input.writeBigUInt64LE(x); input.writeBigUInt64LE(y,8); input.writeBigUInt64LE(BigInt(f),16);
    result.writeBigUInt64LE(BigInt(status)); result.writeBigUInt64LE(actual[1],8);
    inputs.update(input); stream.update(result);
    rows++; defined += status;
    const overflow = signed && a === -(1n << BigInt(width-1)) && b === -1n;
    if (b === 0n || (overflow && !rem)) {
      assert.throws(() => raw(x,y), WebAssembly.RuntimeError);
      if (b === 0n) zeroTraps++;
      else overflowTraps++;
    } else {
      const direct = BigInt.asUintN(width,BigInt(raw(x,y)));
      assert.equal(direct,BigInt.asUintN(width,rem ? a%b : a/b));
      if (!status || direct !== actual[1]) rawMismatches++;
    }
  }
}
// These controls exercise faulty but valid modules, beyond malformed-byte rejection.
let controls = 0;
for (const wide of [0,1]) {
  const min = wide ? -(1n<<63n) : -(1n<<31n);
  assert.throws(() => build(wide,false,'zero')(1n,0n), WebAssembly.RuntimeError);
  assert.throws(() => build(10+wide,false,'overflow')(min,-1n), WebAssembly.RuntimeError);
  assert.equal(build(6+wide,false,'overflow')(min,-1n)[0],1); // strict remainder must be absent
  assert.equal(build(24+wide,false,'mode')(1n,1n)[0],1); // any_nan must be absent
  controls += 4;
}
const digest = stream.digest('hex');
assert.equal(inputs.digest('hex'),'a2af35e7616102cec94f548ee5f578a856e502e2a05cf2a5a81ed884e32c40c9');
assert.equal(digest,'720ce8e48c757104a3eb112606b92b4a3a006a6aebb7d23207c1e5a2085fd785');
assert.deepEqual([rows,defined,zeroTraps,overflowTraps,rawMismatches],[68736,51308,320,8,17104]);
console.log(JSON.stringify({rows,defined,zeroTraps,overflowTraps,rawMismatches,controls,
  guardedStream:digest,moduleSequence:emitted.digest('hex')}));
