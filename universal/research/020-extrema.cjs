// Rattle language/src/Operators.antt float_binary min/max, not minimum/maximum.
// Compare values with signed zero. NaN payloads and strict fault proofs excluded.
'use strict';
const assert=require('node:assert/strict');
function compile(t,ops) {
  const body=[0,...ops,11];
  const bytes=[0,97,115,109,1,0,0,0,1,7,1,96,2,t,t,1,t,3,2,1,0,
               7,5,1,1,102,0,0,10,body.length+2,1,body.length,...body];
  return new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from(bytes))).exports.f;
}
const x=[32,0], y=[32,1];
for(const bits of [32,64]) {
  const single=bits===32, type=single?125:124, ne=single?92:98, lt=ne+1;
  const small=single?2**-149:Number.MIN_VALUE;
  const large=single?(2-2**-23)*2**127:Number.MAX_VALUE;
  const values=[-Infinity,-large,-1,-small,-0,0,small,1,large,Infinity,NaN];
  for(const max of [false,true]) {
    const raw=compile(type,[...x,...y,(single?150:164)+Number(max)]);
    const test=max?[...x,...y]:[...y,...x];
    // select(y,x, isNaN(x) OR ordered comparison)
    const lowered=compile(type,[...y,...x,...x,...x,ne,...test,lt,114,27]);
    let zeros=0,nans=0,checked=0;
    for(const a of values) for(const b of values) {
      const expected=Number.isNaN(b)||a===b ? a :
        Number.isNaN(a) ? b : (max?Math.max:Math.min)(a,b);
      if(!Object.is(raw(a,b),expected)) {
        if(a===0 && b===0) zeros++;
        else if(Number.isNaN(a)!==Number.isNaN(b)) nans++;
        else assert.fail('unexpected raw discrepancy');
      }
      assert.ok(Object.is(lowered(a,b),expected));
      checked++;
    }
    assert.deepEqual([zeros,nans,checked],[1,20,121]);
    console.log({bits,max,zeros,nans,checked});
  }
}
