"""Witness actual Linux std print buffering at each barrier; never fake TLS/stdio."""
import json,os,select,subprocess,sys,time
from pathlib import Path
d,cage,exe,compiler,*mirs=sys.argv[1:]; d=Path(d)
cmd=['bash',cage,exe]
p=subprocess.Popen(cmd,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,bufsize=0)
seen=[]
try:
 for step,exp in enumerate([b'',b'alpha+beta\n',b'',b'gamma',b'',b'P'*1000,b''],1):
  want=f'step {step}\n'.encode()
  # Once the real stderr barrier completes, synchronous writes on stdout are
  # already observable. Read only what is currently in the stdout pipe.
  lim=time.monotonic()+8; raw=b''
  while not raw.endswith(b'\n'):
   assert time.monotonic()<lim and select.select([p.stderr],[],[],max(0,lim-time.monotonic()))[0], (step,raw)
   q=os.read(p.stderr.fileno(),1);assert q,(step,p.poll(),raw);raw+=q
  assert raw==want,(step,raw)
  actual=b''
  while select.select([p.stdout],[],[],0)[0]:
   b=os.read(p.stdout.fileno(),4096)
   if not b:break
   actual+=b
  assert actual==exp,(step,actual[:64],len(actual),len(exp))
  seen.append(actual)
  p.stdin.write(b'!');p.stdin.flush()
 p.stdin.close();p.stdin=None
 tail,stderr=p.communicate(timeout=10)
 assert p.returncode==0 and stderr==b'' and tail==b'Q'*29+b'tail',(p.returncode,stderr,tail)
 seen.append(tail)
finally:
 if p.poll() is None:p.kill();p.wait(timeout=5)
out=b''.join(seen)
(d/'native-lifecycle-stdout.txt').write_bytes(out)
(d/'native-lifecycle.json').write_text(json.dumps({'native_stdout_bytes_per_barrier':[len(b) for b in seen],
   'marks':7,'eof_tail_bytes':len(tail),'window_baseline':1024},indent=2)+'\n')
# The official MIR interpreter captures guest output before exporting it. It
# gives a final byte oracle, not physical per-barrier timing evidence.
r='build/stage3/k17-lifecycle-result.txt'
p=subprocess.run(['bash',cage,compiler,'interpret','--crate-name','streaminterpret','--output',r,*mirs,'build/stage3/streaminterpret.mir'],
 stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=60)
(d/'interpreted-lifecycle-stdout.txt').write_bytes(p.stdout)
(d/'interpreted-lifecycle-stderr.txt').write_bytes(p.stderr)
(d/'interpret-result.txt').write_bytes(Path(r).read_bytes())
assert p.returncode==0 and Path(r).read_text().strip()=='returned 0',(p.returncode,p.stderr)
assert p.stdout==out and p.stderr==b''.join(f'step {i}\n'.encode() for i in range(1,8)),(len(p.stdout),p.stderr)
print('Verified the original native Stream lifecycle barriers and final official interpreter bytes.')
