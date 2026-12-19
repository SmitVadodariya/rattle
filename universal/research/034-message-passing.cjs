'use strict';
// Four-event projection only. No dependencies, overlapping locations or other writers.
// D, F are stores of 1 to data and flag. f, d read flag and data initially zero.
const assert = require('node:assert/strict');
const fs = require('node:fs');
const run = require('node:child_process').execFileSync;
function orders(s) {
  if (!s) return [''];
  return [...s].flatMap(c => orders(s.replace(c,'')).map(t => c+t));
}
const permutations = orders('DFfd');
assert.equal(new Set(permutations).size,24);
function model(writer,reader) {
  const outcomes = {};
  for (const s of permutations) {
    const before = (a,b) => s.indexOf(a)<s.indexOf(b);
    if (writer && !before('D','F')) continue;
    if (reader && !before('f','d')) continue;
    const key = Number(before('F','f'))+','+Number(before('D','d'));
    (outcomes[key] ??= []).push(s);
  }
  // Independently check existence via transitive closure of required edges.
  for (const f of [0,1]) for (const d of [0,1]) {
    const edges = new Set([f?'Ff':'fF',d?'Dd':'dD']);
    if (writer) edges.add('DF');
    if (reader) edges.add('fd');
    for (const k of 'DFfd') for (const i of 'DFfd') for (const j of 'DFfd')
      if (edges.has(i+k) && edges.has(k+j)) edges.add(i+j);
    const cycle = [...'DFfd'].some(i=>edges.has(i+i));
    assert.equal(Boolean(outcomes[[f,d]]),!cycle);
  }
  assert.equal(Object.values(outcomes).flat().length,24 >> (writer+reader));
  return outcomes;
}
const ci = process.env.GITHUB_ACTIONS === 'true';
const path = require('node:path');
const dir = ci ? 'evidence/034' : fs.mkdtempSync(path.join(require('node:os').tmpdir(),'mp-'));
fs.mkdirSync(dir,{recursive:true});
const report = {};
try {
  for (const w of [0,1]) for (const r of [0,1]) {
    const out = model(w,r);
    report['W'+w+'R'+r] = out;
    assert.equal(out['1,0']?.length ?? 0,[6,1,1,0][2*w+r]);
    console.log('W'+w+'R'+r,'stale witnesses',out['1,0'] || []);
    // Standalone instruction fragments, not executable thread harnesses.
    // a0/x0 points to data, a1/x1 to flag, a2/w2 contains 1 on entry.
    for (const arch of ['aarch64','riscv64']) {
      const arm = arch==='aarch64';
      const writer = arm ? ['str w2,[x0]',(w?'stlr':'str')+' w2,[x1]'] :
        ['sw a2,0(a0)',...(w?['fence rw,w']:[]),'sw a2,0(a1)'];
      const reader = arm ? [(r?'ldar':'ldr')+' w3,[x1]','ldr w4,[x0]'] :
        ['lw a3,0(a1)',...(r?['fence r,rw']:[]),'lw a4,0(a0)'];
      const stem = path.join(dir,arch+'-'+w+r);
      const source = ['.text','writer:',...writer,'ret','reader:',...reader,'ret',''].join('\n');
      fs.writeFileSync(stem+'.s',source);
      const prefix = arch+'-linux-gnu-';
      try {run(prefix+'as',['-o',stem+'.o',stem+'.s']);}
      catch(e){if(ci || e.code!=='ENOENT')throw e; console.log('SKIP assembly',stem);continue;}
      const dis = run(prefix+'objdump',['-d',stem+'.o'],{encoding:'utf8'});
      fs.writeFileSync(stem+'.txt',dis);
      const normalized = dis.replace(/\s+/g,' ');
      assert.equal(normalized.includes(arm?'stlr ':'fence rw,w'),!!w);
      assert.equal(normalized.includes(arm?'ldar ':'fence r,rw'),!!r);
    }
  }
  fs.writeFileSync(path.join(dir,'orders.json'),JSON.stringify(report,null,2));
} finally { if(!ci) fs.rmSync(dir,{recursive:true,force:true}); }
