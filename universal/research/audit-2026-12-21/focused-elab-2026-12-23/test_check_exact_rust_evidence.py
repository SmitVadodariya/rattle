import hashlib,json,tempfile,unittest
from pathlib import Path
from check_exact_rust_evidence import verify,InvalidReceipt
class TestReceipts(unittest.TestCase):
 def setUp(self):
  tmp=tempfile.TemporaryDirectory();self.addCleanup(tmp.cleanup);self.d=Path(tmp.name)
  self.n='tests::a';self.b=self.w('ex',b'demo'); src=self.w('inputs/src.rs',b'#[test] fn a() {}')
  self.j('test-inputs.json',{self.n:{'original_path':'antt/src.rs','source_sha256':hashlib.sha256(src.read_bytes()).hexdigest()}})
  self.j('outcomes.json',{self.n:{'exit':0,'verdict':'passed','log':'case-1.stdout'}})
  self.j('binary.json',{'name':'ex','sha256':hashlib.sha256(self.b.read_bytes()).hexdigest(),'bytes':4})
  for f in ('build','roster','case-1'):self.j(f+'.status.json',{'exit':0})
  self.j('roster.argv.json',['/tmp/ex','--list']);self.j('case-1.argv.json',['/tmp/ex',self.n,'--exact','--test-threads=1'])
  self.w('roster.stdout',b'tests::a: test\n')
  self.good='test tests::a ... ok\n\ntest result: ok. 1 passed; 0 failed; 0 ignored; 0 measured; 45 filtered out; finished in 0.01s\n'
  self.w('case-1.stdout',self.good.encode())
 def j(self,k,v):return self.w(k,json.dumps(v).encode())
 def w(self,k,b):
  p=self.d/k;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(b);return p
 def check_bad(self):
  with self.assertRaises(InvalidReceipt):verify(self.d,self.b)
 def test_real_shape(self):self.assertEqual(verify(self.d,self.b)['verified_exact_passes'],1)
 def test_hash_optional(self):self.assertFalse(verify(self.d)['binary_rehashed'])
 def test_zero_tests_is_not_pass(self):self.w('case-1.stdout',self.good.replace('1 passed','0 passed').encode());self.check_bad()
 def test_wrong_name(self):self.w('case-1.stdout',self.good.replace('tests::a','tests::b').encode());self.check_bad()
 def test_ignored(self):self.w('case-1.stdout',self.good.replace('0 ignored','1 ignored').encode());self.check_bad()
 def test_timeout(self):self.j('case-1.status.json',{'exit':124});self.check_bad()
 def test_duplicate_roster(self):self.w('roster.stdout',b'tests::a: test\ntests::a: test\n');self.check_bad()
 def test_absent_from_roster(self):self.w('roster.stdout',b'');self.check_bad()
 def test_tampered_input(self):self.w('inputs/src.rs',b'changed');self.check_bad()
 def test_wrong_binary(self):self.w('ex',b'nope');self.check_bad()
 def test_duplicated_summary(self):self.w('case-1.stdout',(self.good+self.good).encode());self.check_bad()
 def test_missing_exact_flag(self):self.j('case-1.argv.json',['/tmp/ex',self.n]);self.check_bad()
 def test_another_executable(self):self.j('case-1.argv.json',['/tmp/other',self.n,'--exact','--test-threads=1']);self.check_bad()
if __name__=='__main__':unittest.main()
