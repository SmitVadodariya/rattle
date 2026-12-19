'use strict';
const assert = require('node:assert/strict');
// Each contender reads once then attempts CAS(0, id), even after a nonzero read.
// Compare the split check/write variant under exactly the same schedules.
function explore(split) {
  const stats = { schedules: 0, bothReadZero: 0, doubleWins: 0 };
  function walk(pc, word, reads, returns, winners) {
    if (pc.every(p => p === 2)) {
      stats.schedules++;
      const stale = reads.every(x => x === 0);
      if (stale) stats.bothReadZero++;
      assert.equal(winners.length, split && stale ? 2 : 1);
      assert.equal(word, winners.at(-1));
      if (winners.length === 2) stats.doubleWins++;
      if (!split) {
        for (let i = 0; i < 2; i++) {
          assert.equal(returns[i], i + 1 === word ? 0 : word);
          assert.ok(reads[i] === 0 || reads[i] === returns[i]);
        }
      }
      return;
    }
    for (let t = 0; t < 2; t++) {
      if (pc[t] === 2) continue;
      const p = pc.slice(), r = reads.slice(), ret = returns.slice();
      let next = word, wins = winners;
      if (p[t]++ === 0) r[t] = word;
      else {
        ret[t] = split ? r[t] : word;
        if (ret[t] === 0) {
          next = t + 1;
          wins = [...winners, next];
        }
      }
      walk(p, next, r, ret, wins);
    }
  }
  walk([0,0], 0, [], [], []);
  return stats;
}
const atomic = explore(false), split = explore(true);
assert.deepEqual(atomic, { schedules: 6, bothReadZero: 4, doubleWins: 0 });
assert.deepEqual(split, { schedules: 6, bothReadZero: 4, doubleWins: 4 });
console.log({ atomic, split });
