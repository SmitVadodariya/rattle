'use strict';
// node universal/evidence/check-scalar-stdout.cjs [--self-test or stdout-file]
// Compares raw bytes only. Capture stdout separately from stderr and verify
// the producer's exit status and provenance independently.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {createHash} = require('node:crypto');
const receipt = require('./043-reference-receipt.json').preparation;
const sha = bytes => createHash('sha256').update(bytes).digest('hex');
const source = path.join(__dirname, '../fixtures/scalar/src/main.rt');
assert.equal(sha(fs.readFileSync(source)), receipt.original_source_sha256, 'fixture drift');

// Evaluate in 32-bit lanes, independently of the expanded Python expression.
const rows = [];
function emit(a, b) { rows.push(String(Math.imul(a + b, b) >>> 0)); }
const edges = [0,1,2,0x7fffffff,0x80000000,0xfffffffe,0xffffffff];
for (const a of edges) for (const b of edges) emit(a,b);
let seed = 39;
function next() { return seed = (Math.imul(seed,1664525) + 1013904223) >>> 0; }
for (let i = 0; i < 65536; i++) emit(next(),next());
const expected = Buffer.from(rows.join('\n')+'\n');
assert.equal(rows.length, receipt.rows);
assert.equal(sha(expected), receipt.expected_stdout_sha256, 'oracle drift');

function verify(actual) {
  if (actual.equals(expected)) return;
  let i = 0, row = 1, col = 1;
  while (i < actual.length && i < expected.length && actual[i] === expected[i]) {
    if (expected[i++] === 10) { row++; col = 1; }
    else col++;
  }
  const byte = buf => i === buf.length ? 'EOF' : '0x'+buf[i].toString(16).padStart(2,'0');
  throw new Error('byte offset '+i+', row '+row+', column '+col+
    ': expected '+byte(expected)+', got '+byte(actual));
}

function selfTest() {
  verify(Buffer.from(expected));
  const replace = (n, prefix) => Buffer.concat([Buffer.from(prefix),expected.subarray(n)]);
  const invalid = [
    Buffer.alloc(0), expected.subarray(0,-1), expected.subarray(0,-2),
    ...['\n',' ','\t','\0','9\n'].map(s => Buffer.concat([expected,Buffer.from(s)])),
    replace(0,'\ufeff'), replace(0,'0'), replace(2,'0\r\n'),
    replace(1,[0xb0]), replace(8,'0\n2\n2\n2\n'), replace(2,''),
    Buffer.from(expected.toString().replaceAll('\n','\r\n'))
  ];
  for (const bad of invalid) assert.throws(() => verify(bad), /^Error: byte offset /);
  assert.throws(() => verify(invalid[1]), /row 65585, column \d+: expected 0x0a, got EOF/);
  assert.throws(() => verify(invalid[12]), /offset 2, row 2, column 1:/);
  console.log('Self-test only: canonical bytes accepted and '+invalid.length+' mutations rejected');
}

const args = process.argv.slice(2);
if (args.length !== 1) throw new Error('Supply one stdout file or --self-test');
if (args[0] === '--self-test') selfTest();
else {
  const actual = fs.readFileSync(args[0]);
  verify(actual);
  console.log(JSON.stringify({rows: rows.length, bytes: actual.length, sha256: sha(actual)}));
}
