'use strict';
const assert=require('node:assert/strict');
// Shared memory, i32.atomic.rmw.cmpxchg and i32.atomic.rmw.add.
const u=n=>{const a=[];do{a.push((n&127)|(n>127?128:0));n>>>=7;}while(n);return a;};
const sec=(id,a)=>[id,...u(a.length),...a];
const body=a=>[...u(a.length+2),0,...a,11];
const bytes=[0,97,115,109,1,0,0,0,...sec(1,[2,96,3,127,127,127,1,127,96,2,127,127,1,127]),...sec(2,[1,1,109,1,109,2,3,1,1]),...sec(3,[2,0,1]),...sec(7,[3,3,99,97,115,0,0,3,97,100,100,0,1,3,109,101,109,2,0]),...sec(10,[2,...body([32,0,32,1,32,2,254,72,2,0]),...body([32,0,32,1,254,30,2,0])])];

// Import m.m so every worker executes the same module on the same memory.
const {Worker, isMainThread, workerData, parentPort} = require('node:worker_threads');
const workers = 4, rounds = 1024, batch = 16;
const base = 16, counter = 0;
const binary = Uint8Array.from(bytes);

if (!isMainThread) {
  const {id, memory, gate} = workerData;
  const {cas, add} = new WebAssembly.Instance(new WebAssembly.Module(binary),
    {m: {m: memory}}).exports;
  const observations = new Int32Array(rounds), tickets = new Int32Array(rounds * batch);
  for (let i = 0; i < rounds; i++) {
    // Reusable generation barrier, one arrival per worker per race.
    if (Atomics.add(gate, 0, 1) === workers - 1) {
      Atomics.store(gate, 0, 0);
      Atomics.store(gate, 1, i + 1);
      Atomics.notify(gate, 1);
    } else {
      while (Atomics.load(gate, 1) === i)
        assert.notEqual(Atomics.wait(gate, 1, i, 5000), 'timed-out');
    }
    observations[i] = cas(4 * (base + i), 0, id);
    for (let j = 0; j < batch; j++) tickets[i * batch + j] = add(counter, 1);
  }
  parentPort.postMessage({observations, tickets});
} else {
  main().catch(error => { console.error(error); process.exitCode = 1; });
}

async function main() {
  const memory = new WebAssembly.Memory({initial: 1, maximum: 1, shared: true});
  const gate = new Int32Array(new SharedArrayBuffer(8)), pool = [];
  let timer;
  try {
    const jobs = Array.from({length: workers}, (_, i) => new Promise((resolve, reject) => {
      const worker = new Worker(__filename, {workerData: {id: i + 1, memory, gate}});
      pool.push(worker);
      let result;
      worker.once('message', data => { result = data; });
      worker.once('error', reject);
      worker.once('exit', code => code || !result ? reject(Error('worker exit ' + code)) : resolve(result));
    }));
    const results = await Promise.race([Promise.all(jobs), new Promise((_, reject) => {
      timer = setTimeout(() => reject(Error('worker deadline')), 30000);
    })]);
    const words = new Int32Array(memory.buffer);
    const count = workers * rounds * batch, seen = new Uint8Array(count);
    if (process.env.GITHUB_ACTIONS === 'true' && require('node:fs').existsSync('evidence')) {
      const fs = require('node:fs');
      fs.writeFileSync('evidence/031.wasm', binary);
      fs.writeFileSync('evidence/031-results.json', JSON.stringify({
        workers, rounds, batch, counter: words[counter], winners: Array.from(words.slice(base, base + rounds)),
        traces: results.map(r => ({observations: Array.from(r.observations), tickets: Array.from(r.tickets)}))
      }));
    }
    assert.equal(words[counter], count);
    for (const {tickets} of results) {
      assert.equal(tickets.length, rounds * batch);
      let previous = -1;
      for (const ticket of tickets) {
        assert.ok(ticket > previous && ticket < count);
        assert.equal(seen[ticket]++, 0, 'duplicate ticket ' + ticket);
        previous = ticket;
      }
    }
    assert.ok(seen.every(n => n === 1));
    for (let i = 0; i < rounds; i++) {
      const winner = words[base + i];
      assert.ok(winner >= 1 && winner <= workers);
      results.forEach(({observations}, t) =>
        assert.equal(observations[i], t + 1 === winner ? 0 : winner, 'race ' + i));
    }
    assert.ok(words.subarray(1, base).every(x => !x));
    assert.ok(words.subarray(base + rounds).every(x => !x));
    console.log({workers, races: rounds, uniqueTickets: count, scope: 'WASM worker stress'});
  } finally {
    clearTimeout(timer);
    await Promise.all(pool.map(w => w.terminate()));
  }
}
