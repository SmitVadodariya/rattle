import re,sys,json,pathlib
lines=pathlib.Path(sys.argv[1]).read_text().splitlines();ids={};calls={};cur=None
for row in lines:
 m=re.search(r'\bfunc\[(\d+)\] <([^>]+)>:',row)
 if m:
  cur=m[2];ids[cur]=int(m[1]);calls[cur]=[]
 else:
  m=re.search(r'\bcall (\d+) <([^>]+)>',row)
  if m: calls[cur].append((int(m[1]),m[2]))
expect={'store_option':[],'load_option':[],'change':['store_option'],'lent':['store_option','change','load_option'],'adapter':['lent']}
if set(calls)!=set(expect): raise ValueError((ids,calls))
for k,expected in expect.items():
 if calls[k]!=[(ids[x],x) for x in expected]:raise ValueError((k,calls[k],expected))
print(json.dumps(calls,sort_keys=True))
