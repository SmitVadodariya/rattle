"""Source-to-source comparison for identical bounded mathematical typed fixtures.
Usage: python compare_baseline.py BASELINE.zip INTEGRATED.zip
Records differing full verdict and exact dependency suffix; no normalization.
"""
import json,sys,zipfile
def decode(b):
 tag=b[0]
 if tag not in (0,1,2): raise ValueError(f"nonstandard result {tag}")
 i=2+b[1] if tag==2 else 1;h,c=b[:i],[]
 for _ in range(4):
  n=s=0
  while True:
   k=b[i];i+=1;n|=(k&127)<<s;s+=7
   if k<128:break
   if s>=70:raise ValueError("cost width")
  c.append(n)
 return h,c,b[i:]
def compare(first,second):
 results={}
 with zipfile.ZipFile(first) as a,zipfile.ZipFile(second) as b:
  for mode in ("normal","plain","audit"):
   files=lambda z: {n for n in z.namelist() if n.startswith(mode+"/session-") and n.endswith((".in",".open",".out",".antt"))}
   if files(a)!=files(b):raise ValueError("inventory mismatch "+mode)
   r=results[mode]={"frames":0,"identical_replies":0,"exact_verdict_and_deps":0,"cost_only":0,"mismatches":[]}
   for n in sorted(files(a)):
    x,y=a.read(n),b.read(n)
    if not n.endswith(".out"):
     if x!=y: raise ValueError("actual source, request or open mismatch "+n)
     continue
    hx,cx,dx=decode(x);hy,cy,dy=decode(y)
    r["frames"]+=1
    if x==y:r["identical_replies"]+=1
    if hx==hy and dx==dy:
     r["exact_verdict_and_deps"]+=1
     if x!=y:r["cost_only"]+=1
    else:
     r["mismatches"].append({"frame":n,"baseline_verdict":hx.hex(),"integrated_verdict":hy.hex(),"baseline_dependencies":dx.hex(),"integrated_dependencies":dy.hex()})
   if r["frames"]!=137:raise ValueError("unexpected frame count "+mode)
  return results
if __name__=="__main__":print(json.dumps(compare(*sys.argv[1:]),indent=2))
