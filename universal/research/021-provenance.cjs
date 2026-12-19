// Block-only executable model of Bytes.antt read_provenance and Memory.antt.
// Tag arrays are verification metadata. Raw WASM bytes alone cannot recover them.
'use strict';
const assert=require('node:assert/strict');
const blocks=[];
function cast(address) {
  return blocks.findIndex(b=>b.live && b.exposed && address>=b.lo && address<b.hi &&
    !b.holes.some(([l,h])=>l<=address && address<h));
}
function access({id,address},size,align,write=false) {
  if(address%align) return false;
  if(!size) return true;
  const b=blocks[id];
  return !!b && b.live && (!write||b.writable) && address>=b.lo &&
    address+size<=b.hi && !b.holes.some(([l,h])=>address<h && address+size>l);
}
function encode(address,id,width,little) {
  const a=Array.from({length:width},(_,i)=>({
    value:Number((address>>BigInt(8*i))&255n),id
  }));
  return little?a:a.reverse();
}
function decode(bytes,little) {
  const data=Buffer.from(bytes.map(b=>b.value));
  const view=new DataView(data.buffer,data.byteOffset,data.length);
  const address=bytes.length===4?BigInt(view.getUint32(0,little)):view.getBigUint64(0,little);
  return {address,id:bytes.every(b=>b.id===bytes[0].id)?bytes[0].id:-1};
}
let cases=0;
for(const width of [4,8]) for(const little of [true,false]) {
  const limit=1n<<BigInt(width*8);
  for(const address of [0n,1n,0x12345678n,limit/2n,limit-1n]) {
    const original=encode(address,0,width,little);
    const replacement=encode(address,1,width,little);
    const full=(1<<width)-1;
    for(let mask=0;mask<=full;mask++) {
      const bytes=original.map((b,i)=>mask&(1<<i)?replacement[i]:b);
      assert.deepEqual(decode(bytes,little),{address,id:mask===0?0:mask===full?1:-1});
      cases++;
    }
    for(let i=0;i<width;i++) {
      const bytes=original.slice();
      bytes[i]={value:bytes[i].value,id:-1};
      assert.deepEqual(decode(bytes,little),{address,id:-1});
      cases++;
    }
  }
}
const block=()=>({lo:4096n,hi:16384n,live:true,exposed:false,writable:true,holes:[]});
blocks.push(block());
const old=decode(encode(4096n,0,4,true),true);
assert.equal(cast(old.address),-1);
blocks[0].exposed=true;
assert.equal(cast(old.address),0);
assert.equal(cast(16384n),-1);
blocks[0].live=false;
blocks.push(block());
assert.equal(cast(old.address),-1);
blocks[1].exposed=true;
const fresh={address:old.address,id:cast(old.address)};
assert.equal(fresh.id,1);
assert.equal(access(old,4n,4n),false);
assert.equal(access(fresh,4n,4n),true);
blocks[1].holes.push([8192n,12288n]);
assert.equal(cast(8192n),-1);
assert.equal(access({id:1,address:8190n},4n,2n),false);
assert.equal(access({id:1,address:8188n},4n,4n),true);
blocks[1].writable=false;
assert.equal(access(fresh,4n,4n,true),false);
assert.equal(access(old,0n,4n,true),true);
assert.equal(access({id:-1,address:1n},0n,4n),false);
assert.equal(cases,2840);
console.log({cases,policy:13});
