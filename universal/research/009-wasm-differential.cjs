const assert=require('node:assert/strict');
const U=x=>BigInt.asUintN(32,x), S=x=>BigInt.asIntN(32,x);
const ops={106:(a,b)=>a+b,107:(a,b)=>a-b,108:(a,b)=>a*b,113:(a,b)=>a&b,114:(a,b)=>a|b,115:(a,b)=>a^b,116:(a,b)=>a<<(b%32n),117:(a,b)=>S(a)>>(b%32n),118:(a,b)=>a>>(b%32n)};
function interpret(code,args){const stack=[];for(let i=0;i<code.length;i++){const op=code[i];if(op===32){const index=code[++i];if(index>=args.length||index===undefined)throw Error('invalid local');stack.push(U(BigInt(args[index])));}else{if(!Object.hasOwn(ops,op)||stack.length<2)throw Error('unsupported or invalid instruction');const b=stack.pop(),a=stack.pop();stack.push(U(ops[op](a,b)));}}if(stack.length!==1)throw Error('invalid result stack');return stack[0];}
function leb(n){const b=[];do{const v=n%128;n=Math.floor(n/128);b.push(v+(n?128:0));}while(n);return b;}
const sec=(id,b)=>[id,...leb(b.length),...b];
function compile(code){const body=[0,...code,11];return new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from([0,97,115,109,1,0,0,0,...sec(1,[1,96,2,127,127,1,127]),...sec(3,[1,0]),...sec(7,[1,1,102,0,0]),...sec(10,[1,...leb(body.length),...body])]))).exports.f;}
let seed=0x12345678;function rand(){seed^=seed<<13;seed^=seed>>>17;seed^=seed<<5;return seed>>>0;}
const keys=Object.keys(ops).map(Number);let tests=0,mutants=0,detected=0;
for(let p=0;p<1000;p++){const code=[32,rand()%2];for(let j=0,n=1+rand()%40;j<n;j++)code.push(32,rand()%2,keys[rand()%keys.length]);const f=compile(code);const mutant=code.slice();mutant[4]=keys[(keys.indexOf(mutant[4])+1)%keys.length];const g=compile(mutant);let found=false;for(let k=0;k<64;k++){const a=rand(),b=rand(),expected=interpret(code,[a,b]);assert.equal(BigInt(f(a,b)>>>0),expected);if(BigInt(g(a,b)>>>0)!==expected)found=true;tests++;}mutants++;if(found)detected++;}
for(const bad of [[255],[106],[32,2],[32,0,32,1]])assert.throws(()=>interpret(bad,[1,2]));
console.log(JSON.stringify({tests,programs:1000,mutants,detected,invalidRejected:4}));
