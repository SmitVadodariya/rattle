'use strict';
const assert = require('node:assert/strict');
const fs = require('node:fs');
const p = process.argv[2];
const all = {};
for (const [name, expected] of [['original',2],['changed',3]]) {
  const m = new WebAssembly.Module(fs.readFileSync(p+'/'+name+'.wasm'));
  assert.deepEqual(WebAssembly.Module.imports(m), []);
  assert.deepEqual(WebAssembly.Module.exports(m),[{name:'lent',kind:'function'}]);
  const f = new WebAssembly.Instance(m).exports.lent;
  const observations = [];
  for(let v=256;v>=0;v--) {
    const r = f(v);
    assert.equal(r,expected);
    observations.push([v,r]);
  }
  all[name] = observations;
}
assert.ok(all.original.every(([v,r],i) => all.changed[i][0]===v && all.changed[i][1]===r+1));
fs.writeFileSync(p+'/wasm-outputs.json',JSON.stringify(all)+'\n');
console.log('514 source-derived observations differ exactly at the observed payload');
