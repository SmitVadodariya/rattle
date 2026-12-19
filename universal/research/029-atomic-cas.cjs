'use strict';
const assert=require('node:assert/strict');
// Bounded abstract atomic CAS, two contenders, shared word initially zero.
let schedules=0;
function visit(pc,word,expected,success){
 if(pc.every(x=>x===2)){assert.equal(success.filter(Boolean).length,1);assert.ok(word===1||word===2);schedules++;return;}
 for(let t=0;t<2;t++)if(pc[t]<2){
 const p=pc.slice(),e=expected.slice(),s=success.slice();let w=word;
 if(p[t]++===0)e[t]=w;
 else {s[t]=w===0;if(s[t])w=t+1;}
 visit(p,w,e,s);
 }
}
visit([0,0],0,[],[]);
assert.equal(schedules,6);
// Nonatomic check-then-write counterexample: both observe zero before either writes.
let w=0;const a=w===0,b=w===0;if(a)w=1;if(b)w=2;
assert.equal(Number(a)+Number(b),2);
console.log({schedules,atomicSingleWinner:true,nonatomicCounterexample:true});
