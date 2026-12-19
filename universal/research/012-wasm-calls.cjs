// node universal/research/012-wasm-calls.cjs
// Trusted fixtures only. Recursive triangular sum via a typed function table.
const assert = require('node:assert/strict');
const section = (id, data) => [id, data.length, ...data];
const body = code => [code.length+2, 0, ...code, 11];
const sum = [
  32,0, 69, 4,127, 65,0, 5, // if n == 0 then 0 else
  32,0, 32,0, 65,1, 107, 16,0, 106, 11 // n + sum(n-1)
];
const dispatch = [32,0,32,1,17,0,0];
const bytes = Uint8Array.from([0,97,115,109,1,0,0,0,
  ...section(1,[2,96,1,127,1,127,96,2,127,127,1,127]),
  ...section(3,[2,0,1]),
  ...section(4,[1,112,0,3]),
  ...section(7,[1,1,102,0,1]),
  ...section(9,[1,0,65,0,11,2,0,1]),
  ...section(10,[2,...body(sum),...body(dispatch)])
]);
const f = new WebAssembly.Instance(new WebAssembly.Module(bytes)).exports.f;

// Decode the restricted instruction bodies, including both arms before execution.
function decode(code) {
  let pc = 0;
  function read() {
    if (pc >= code.length) throw Error('truncated');
    return code[pc++];
  }
  function block() {
    const nodes = [];
    while (pc < code.length && ![5,11].includes(code[pc])) {
      const op = read();
      if (op === 4) {
        assert.equal(read(),127);
        const yes = block();
        assert.equal(read(),5);
        const no = block();
        assert.equal(read(),11);
        nodes.push([op,yes,no]);
      } else if (op === 17) {
        assert.equal(read(),0);
        assert.equal(read(),0);
        nodes.push([op]);
      } else if ([32,65,16].includes(op)) {
        const arg = read();
        assert.ok(arg < 2 && (op !== 16 || arg === 0));
        nodes.push([op,arg]);
      } else if ([69,106,107].includes(op)) nodes.push([op]);
      else throw Error('unsupported instruction');
    }
    return nodes;
  }
  const tree = block();
  assert.equal(pc,code.length);
  return tree;
}
const functions = [decode(sum),decode(dispatch)];
function run(id,args,depth=0) {
  if (depth > 300) throw Error('fixture depth limit');
  const stack = [];
  function pop() { assert.ok(stack.length); return stack.pop(); }
  function execute(nodes) {
    for (const [op,a,b] of nodes) {
      switch(op) {
        case 32: assert.ok(a < args.length); stack.push(args[a]); break;
        case 65: stack.push(a); break;
        case 69: stack.push(Number(pop() === 0)); break;
        case 4: execute(pop() ? a : b); break;
        case 16: stack.push(run(a,[pop()],depth+1)); break;
        case 17: {
          const index = pop() >>> 0;
          // slot 1 has a binary signature, slot 2 is empty.
          if (index !== 0) throw new RangeError('table trap');
          stack.push(run(0,[pop()],depth+1));
          break;
        }
        case 106: stack.push((pop()+pop())|0); break;
        case 107: { const rhs=pop(); stack.push((pop()-rhs)|0); break; }
        default: throw Error('unsupported');
      }
    }
  }
  execute(functions[id]);
  assert.equal(stack.length,1);
  return pop();
}
let values=0, traps=0;
for (let n=0; n<=256; n++) {
  const expected=n*(n+1)/2;
  assert.equal(run(1,[n,0]),expected);
  assert.equal(f(n,0),expected);
  values++;
  for (const index of [1,2,3,-1]) {
    assert.throws(()=>run(1,[n,index]),/table trap/);
    assert.throws(()=>f(n,index),WebAssembly.RuntimeError);
    traps++;
  }
}
assert.throws(()=>decode(sum.slice(0,-1)));
assert.throws(()=>decode([4,127,65,0,5,255,11]),/unsupported/);
console.log({values,traps,decoderRejections:2});
