const assert=require('node:assert/strict');
const sec=(id,b)=>[id,b.length,...b],body=b=>[b.length+2,0,...b,11];
function build(types,indices,bodies){return new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from([0,97,115,109,1,0,0,0,...sec(1,[types.length,...types.flat()]),...sec(3,[indices.length,...indices]),...sec(7,[1,1,102,0,indices.length-1]),...sec(10,[bodies.length,...bodies.flatMap(body)])]))).exports.f;}
const binary=[96,2,127,127,1,127],unary=[96,1,127,1,127];
const vals=[...Array.from({length:256},(_,i)=>i),-1,-2,-2147483648,2147483647,2147483648,4294967295,4294967294,256,65536];
let comparisons=0,conversions=0,branches=0,loops=0,calls=0;
const S=x=>BigInt.asIntN(32,BigInt(x)),U=x=>BigInt.asUintN(32,BigInt(x));
for(const [op,ref] of [[70,(a,b)=>U(a)===U(b)],[71,(a,b)=>U(a)!==U(b)],[72,(a,b)=>S(a)<S(b)],[73,(a,b)=>U(a)<U(b)],[74,(a,b)=>S(a)>S(b)],[75,(a,b)=>U(a)>U(b)],[76,(a,b)=>S(a)<=S(b)],[77,(a,b)=>U(a)<=U(b)],[78,(a,b)=>S(a)>=S(b)],[79,(a,b)=>U(a)>=U(b)]]){const f=build([binary],[0],[[32,0,32,1,op]]);for(const a of vals)for(const b of vals){assert.equal(f(a,b),Number(ref(a,b)));comparisons++;}}
for(const [op,ref] of [[172,S],[173,U]]){const f=build([[96,1,127,1,126]],[0],[[32,0,op]]);for(const a of vals){assert.equal(f(a),ref(a));conversions++;}}
const wrap=build([[96,1,126,1,127]],[0],[[32,0,167]]);for(const a of [...vals.map(BigInt),2n**63n-1n,-(2n**63n),2n**32n]){assert.equal(BigInt(wrap(a)>>>0),U(a));conversions++;}
const choose=build([binary],[0],[[32,0,32,1,72,4,127,32,0,5,32,1,11]]);for(const a of vals)for(const b of vals){assert.equal(BigInt(choose(a,b)),S(a)<S(b)?S(a):S(b));branches++;}
const loop=build([unary],[0],[[2,64,3,64,32,0,69,13,1,32,0,65,1,107,33,0,12,0,11,11,32,0]]);for(let a=0;a<=1024;a++){assert.equal(loop(a),0);loops++;}
const call=build([unary],[0,0],[[32,0,65,1,106],[32,0,16,0,16,0]]);for(const a of vals){assert.equal(BigInt(call(a)>>>0),U(BigInt(a)+2n));calls++;}
console.log({comparisons,conversions,branches,loops,calls,total:comparisons+conversions+branches+loops+calls});
