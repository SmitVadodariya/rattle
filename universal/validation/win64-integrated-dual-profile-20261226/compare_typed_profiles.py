"""Cross-profile audit for native typed wire evidence from genuine CI ZIPs.
Usage: python compare_typed_profiles.py LINUX_TYPED.zip WINDOWS_TYPED.zip
The exact raw dependencies and verdict reasons must agree, not only tags.
"""
import json,sys,zipfile
def decode(b):
 tag=b[0]
 if tag not in (0,1,2): raise ValueError(f"unsupported tag {tag}")
 i=2+b[1] if tag==2 else 1
 h,c=b[:i],[]
 for _ in range(4):
  n,s=0,0
  while True:
   k=b[i];i+=1;n|=(k&127)<<s;s+=7
   if k<128: break
   if s>=70: raise ValueError("oversized cost")
  c.append(n)
 return h,c,b[i:]
def compare(first,second):
 with zipfile.ZipFile(first) as a,zipfile.ZipFile(second) as b:
  files=lambda z: {n for n in z.namelist() if n.startswith('normal/session-') and n.endswith(('.in','.open','.out','.antt'))}
  if files(a)!=files(b): raise ValueError("inventory")
  result={"frames":0,"verdict_dependencies_equal":0,"byte_equal":0,"cost_only_differences":[]}
  for n in sorted(files(a)):
   x,y=a.read(n),b.read(n)
   if not n.endswith('.out'):
    if x!=y: raise ValueError("fixture/request/open mismatch: "+n)
    continue
   hx,cx,dx=decode(x);hy,cy,dy=decode(y)
   result["frames"]+=1
   if hx!=hy or dx!=dy: raise ValueError("semantic/dependency mismatch: "+n)
   result["verdict_dependencies_equal"]+=1
   if x==y: result["byte_equal"]+=1
   else: result["cost_only_differences"].append({"frame":n,"first":cx,"second":cy})
  if result["frames"]!=137: raise ValueError("unexpected counts")
  return result
if __name__=="__main__":print(json.dumps(compare(*sys.argv[1:]),indent=2))
