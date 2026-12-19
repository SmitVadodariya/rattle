'use strict';
const assert=require('node:assert/strict');
// Shared memory, i32.atomic.rmw.cmpxchg and i32.atomic.rmw.add.
const u=n=>{const a=[];do{a.push((n&127)|(n>127?128:0));n>>>=7;}while(n);return a;};
const sec=(id,a)=>[id,...u(a.length),...a];
const body=a=>[...u(a.length+2),0,...a,11];
const bytes=[0,97,115,109,1,0,0,0,...sec(1,[2,96,3,127,127,127,1,127,96,2,127,127,1,127]),...sec(3,[2,0,1]),...sec(5,[1,3,1,1]),...sec(7,[3,3,99,97,115,0,0,3,97,100,100,0,1,3,109,101,109,2,0]),...sec(10,[2,...body([32,0,32,1,32,2,254,72,2,0]),...body([32,0,32,1,254,30,2,0])])];
const {cas,add,mem}=new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from(bytes))).exports;
const a=new Int32Array(mem.buffer);let checks=0;
const vals=[0,1,-1,2147483647,-2147483648,123456789];
for(const old of vals)for(const expected of vals)for(const replacement of vals){
 a[0]=old;assert.equal(cas(0,expected,replacement),old);assert.equal(a[0],old===expected?replacement:old);checks++;
}
for(const old of vals)for(const delta of vals){a[0]=old;assert.equal(add(0,delta),old);assert.equal(a[0],(old+delta)|0);checks++;}
for(const address of [1,65535,65536,-4]){assert.throws(()=>cas(address,0,1),WebAssembly.RuntimeError);assert.throws(()=>add(address,1),WebAssembly.RuntimeError);}
console.log({checks,traps:8,scope:'single-agent atomic instruction semantics'});
