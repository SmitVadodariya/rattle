import hashlib, importlib.util, json, tempfile, unittest
from pathlib import Path
s=importlib.util.spec_from_file_location('v',Path(__file__).with_name('verify-case.py'));v=importlib.util.module_from_spec(s);s.loader.exec_module(v)
class Capture(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.p=Path(self.tmp.name); self.record=self.p/'record.json'
  self.d={k:'demonstration-only' for k in ('run','attempt','job','case','source','revision','toolchain','host','target','utc','oracle_source')};self.d.update(mode='native-hosted',privacy='owner-private',outcome='pass',argv=['example'],exit=0,files={})
  for role,b in {'input':b'fixture','stdin':b'','expected':b'yes\n','stdout':b'yes\n','stderr':b''}.items():
   (self.p/role).write_bytes(b);self.d['files'][role]={'path':role,'sha256':hashlib.sha256(b).hexdigest(),'bytes':len(b)}
 def runcheck(self):self.record.write_text(json.dumps(self.d));return v.verify(self.record)
 def test_exact(self):self.assertEqual(self.runcheck()['checked'],5)
 def test_corrupt(self):
  (self.p/'stdout').write_bytes(b'no')
  with self.assertRaises(ValueError):self.runcheck()
 def test_missing(self):
  self.d.update(outcome='skipped',exit=None,exit_note='not reached');self.d['files']['stdout']={'unavailable':'no process ran'}
  self.assertEqual(self.runcheck()['missing'],['stdout'])
 def test_missing_pass(self):
  self.d['files']['stderr']={'unavailable':'lost'}
  with self.assertRaises(ValueError):self.runcheck()
 def test_wrong_oracle(self):
  self.d['files']['expected']=self.d['files']['input']
  with self.assertRaises(ValueError):self.runcheck()
 def test_escape(self):
  self.d['files']['input']['path']='../unrelated'
  with self.assertRaises(ValueError):self.runcheck()
 def test_reason(self):
  self.d.update(outcome='not-run',exit=None)
  with self.assertRaises(ValueError):self.runcheck()
if __name__=='__main__':unittest.main()

