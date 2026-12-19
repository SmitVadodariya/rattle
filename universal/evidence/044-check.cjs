'use strict';
// Run from the repository root with a path to full scalar stdout.
const fs = require('node:fs');
const assert = require('node:assert/strict');
const crypto = require('node:crypto');
const {spawnSync} = require('node:child_process');
const os = require('node:os');
const path = require('node:path');
const receipt = require('./043-reference-receipt.json').preparation;
const sha = data => crypto.createHash('sha256').update(data).digest('hex');
const probe = fs.readFileSync(path.join(__dirname, '043-reference-main.rt'));
assert.equal(sha(probe), receipt.reference_source_sha256);
assert.equal(sha(fs.readFileSync('universal/fixtures/scalar/src/main.rt')), receipt.original_source_sha256);
const bytes = fs.readFileSync(process.argv[2]);
assert.equal(sha(bytes), receipt.expected_stdout_sha256);
const rows = bytes.toString('ascii').trimEnd().split('\n').map(BigInt);
assert.equal(rows.length, receipt.rows);
function sums(xs) {
  return [xs.reduce((s,x) => s+x,0n), xs.reduce((s,x,i) => s+BigInt(i+1)*x,0n)];
}
const exact = sums(rows);
assert.equal(typeof receipt.weighted_sum, 'string');
assert.deepEqual(exact, [BigInt(receipt.sum), BigInt(receipt.weighted_sum)]);
assert.ok(probe.toString().includes('weighted != '+receipt.weighted_sum+'u64'));
assert.notEqual(BigInt(Number(exact[1])), exact[1]);

// Consecutive changes +1,-2,+1 preserve both the sum and its first moment.
const altered = rows.slice();
assert.deepEqual(rows.slice(1,4), [1n,4n,1n]);
altered.splice(1,3,2n,2n,2n);
assert.deepEqual(sums(altered), exact);
const changed = altered.join('\n')+'\n';
assert.notEqual(sha(changed), receipt.expected_stdout_sha256);
const dir = fs.mkdtempSync(path.join(os.tmpdir(),'rattle044-'));
try {
  const file = path.join(dir,'changed.txt');
  fs.writeFileSync(file, changed);
  const check = spawnSync(process.execPath,['universal/research/040-compare-scalar.cjs',file],{encoding:'utf8'});
  assert.equal(check.status,1);
  assert.match(check.stderr,/AssertionError.*row 1/);
  console.log('044 verified',rows.length,'rows, exact weighted sum',String(exact[1]),'and rejected equal-sum mutation');
} finally {
  fs.rmSync(dir,{recursive:true,force:true});
}
