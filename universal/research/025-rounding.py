"""Binary32/64 finite input arithmetic. Independent exact rational oracle.
Run with Python 3 and Node. No external dependencies. NaN payloads excluded.
"""
from fractions import Fraction as F
import json, random, subprocess

# Pass integer bits across the JS interface. Reinterpret within WASM to
# preserve negative zero and avoid intermediate JS floating-point arithmetic.
NODE = r"""
const [bits,rows]=JSON.parse(require('fs').readFileSync(0,'utf8'));
const small=bits===32, t=small?127:126, cast=small?190:191;
const funcs=[0,1,2,3].map(k=>{
  const body=[0,32,0,cast,32,1,cast,(small?146:160)+k,small?188:189,11];
  return new WebAssembly.Instance(new WebAssembly.Module(Uint8Array.from([
    0,97,115,109,1,0,0,0,1,7,1,96,2,t,t,1,t,3,2,1,0,7,5,1,1,102,0,0,
    10,body.length+2,1,body.length,...body]))).exports.f;
});
const word=small?Number:BigInt;
console.log(JSON.stringify(rows.map(([a,b,k])=>
  String(BigInt.asUintN(bits,BigInt(funcs[k](word(a),word(b))))))));
"""

def check(bits):
    p=23 if bits==32 else 52
    bias=127 if bits==32 else 1023
    sign=1<<(bits-1)
    inf=sign-(1<<p)
    def decode(x):
        e,m=divmod(x%sign,1<<p)
        value=(m+((1<<p) if e else 0))*F(2)**(max(e,1)-bias-p)
        return -value if x&sign else value
    def rounded(x):
        # Locate the binade using integer bit lengths. At the subnormal
        # boundary freeze the quantum. Carry into next binade is automatic.
        x=abs(x)
        e=x.numerator.bit_length()-x.denominator.bit_length()
        if x<F(2)**e: e-=1
        e=max(e,1-bias)
        scaled=x/F(2)**(e-p)
        q,r=divmod(scaled.numerator,scaled.denominator)
        twice=r*2
        q+=twice>scaled.denominator or (twice==scaled.denominator and q%2)
        return min(inf,((e+bias-1)<<p)+q)
    def oracle(a,b,k):
        x,y=decode(a),decode(b)
        neg=(a^b)&sign
        if k==3 and not y:
            return None if not x else neg|inf
        if k>=2:
            z=x*y if k==2 else x/y
        else:
            z=x+y if k==0 else x-y
            neg=sign if z<0 else 0
            if not z and not x and not y:
                neg=a & (b^(sign if k else 0)) & sign
        return neg | (rounded(z) if z else 0)
    one=bias<<p
    samples=[0,1,2,(1<<p)-1,1<<p,one-1,one,one+1,one+2,
             (bias-p-1)<<p,(bias+1)<<p,inf-1,inf-2]
    samples+=[sign|v for v in samples]
    rng=random.Random(2500+bits)
    def finite(): return rng.randrange(inf) | rng.choice([0,sign])
    pairs=[(a,b) for a in samples for b in samples]
    pairs.extend((finite(),finite()) for _ in range(2048))
    rows=[(str(a),str(b),k) for a,b in pairs for k in range(4)]
    actual=json.loads(subprocess.check_output(['node','-e',NODE],
                      input=json.dumps([bits,rows]).encode(),timeout=30))
    if len(actual)!=len(rows): raise ValueError('missing output')
    for (a,b,k),raw in zip(rows,actual):
        got=int(raw)
        expected=oracle(int(a),int(b),k)
        if not ((got%sign>inf) if expected is None else got==expected):
            raise ValueError((bits,k,a,b,expected,got))
    print(bits,len(rows),'rounding checks passed')
if __name__=='__main__':
    for bits in (32,64): check(bits)
