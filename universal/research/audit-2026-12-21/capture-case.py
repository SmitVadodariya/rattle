#!/usr/bin/env python3
"""Capture one explicitly selected ordinary test. Use an isolated runner; never pass secrets.
Run as: python3 capture-case.py --meta context.json --fixture input --stdin empty --expected oracle --out NEW_DIR -- executable args...
"""
import argparse, datetime, hashlib, json, os, shutil, subprocess, sys
from pathlib import Path
def main():
 p=argparse.ArgumentParser(description=__doc__)
 for key in ['meta','fixture','stdin','expected','out']:p.add_argument('--'+key,required=True,type=Path)
 p.add_argument('--timeout',type=int,default=120); p.add_argument('cmd',nargs=argparse.REMAINDER);a=p.parse_args()
 cmd=a.cmd[1:] if a.cmd[:1]==['--'] else a.cmd
 if not cmd or not 1<=a.timeout<=86400:p.error('explicit command and bounded timeout required')
 d=json.loads(a.meta.read_text('utf8'))
 required=('run','attempt','job','case','source','revision','toolchain','host','target','mode','privacy','oracle_source')
 if any(k not in d for k in required):p.error('missing provenance in supplied metadata')
 d={k:d[k] for k in required}
 if d['privacy'] not in ('owner-private','restricted','public-reviewed'):p.error('invalid audience')
 out=a.out;out.mkdir(mode=0o700,parents=False,exist_ok=False)
 d.update(argv=cmd,utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),exit=None,outcome='not-run',exit_note='checkpoint: process not yet finished',files={})
 def descriptor(fn):
  path=out/fn;h=hashlib.sha256();n=0
  with path.open('rb') as stream:
   for block in iter(lambda:stream.read(1048576),b''):n+=len(block);h.update(block)
  return {'path':fn,'bytes':n,'sha256':h.hexdigest()}
 def checkpoint():
  tmp=out/'record.json.tmp';tmp.write_text(json.dumps(d,indent=2)+'\n');os.replace(tmp,out/'record.json')
 for role,path in [('input',a.fixture),('stdin',a.stdin),('expected',a.expected)]:
  if not path.is_file():p.error('only an explicitly supplied regular-file fixture/stdin/expectation is allowed')
  shutil.copyfile(path,out/role);d['files'][role]=descriptor(role)
 for role in ['stdout','stderr']:d['files'][role]={'unavailable':'process not yet finished'}
 checkpoint()
 launched=False
 try:
  with (out/'stdin').open('rb') as freshin,(out/'stdout').open('wb') as so,(out/'stderr').open('wb') as se:
   proc=subprocess.Popen(cmd,stdin=freshin,stdout=so,stderr=se,shell=False);launched=True
   try:
    d['exit']=proc.wait(timeout=a.timeout);d.pop('exit_note',None)
    d['outcome']='observed'
   except subprocess.TimeoutExpired:
    proc.kill();d['exit']=proc.wait();d['outcome']='timeout';d['exit_note']='captured the direct child until timeout; not a completed run'
 except OSError as exc:
  d['exit_note']='launch did not complete: '+type(exc).__name__
 finally:
  for role in ['stdout','stderr']:
   if launched:d['files'][role]=descriptor(role)
   else:
    d['files'][role]={'unavailable':'test executable was not launched'}
    (out/role).unlink(missing_ok=True)
  if d['outcome']=='observed':d['outcome']='pass' if d['exit']==0 and d['files']['stdout']['sha256']==d['files']['expected']['sha256'] else 'fail'
  d['finished_utc']=datetime.datetime.now(datetime.timezone.utc).isoformat();checkpoint()
 return 0 if d['outcome']=='pass' else 1
if __name__=='__main__':sys.exit(main())

