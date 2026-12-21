"""Inspect the immutable upstream-checker receipt; not a second kernel proof."""
import base64,hashlib,io,pathlib,re,sys,zipfile
def verify(b):
 def must(x,why):
  if not x: raise ValueError(why)
 must(hashlib.sha256(b).hexdigest()=='96f0f6e679d5cfaaafe083896a087ca6bb571aac2f499209b5ff0cd3e8c11784','ZIP digest')
 z=zipfile.ZipFile(io.BytesIO(b));must(z.testzip() is None,'corrupt ZIP')
 pos=z.read('positive.antt').decode()
 declarations=re.findall(r'^pub (\w+) : .+\n\1 = refl$',pos,re.M)
 must(len(set(declarations))==len(declarations)==24,'expected 24 definitional equalities')
 must('option_ty = instance_of 17723169604853152851 (to_args [ scalar (int u8) ])' in pos,'wrong nominal')
 must('pub native_ptr_size : sz x86_64 ptr_ty ≡ 8' in pos and 'pub wasm_ptr_size : sz wasm_geometry ptr_ty ≡ 4' in pos,'target widths')
 must('39 declaration(s) admitted, 0 rejected, 0 with holes; nothing from the cache (64 imported module(s) elaborated)' in z.read('positive.log').decode(),'positive verification coverage')
 for key,name in [('pointer','wasm_ptr_size'),('field','wasm_some_field'),('tag','wasm_some_tag')]:
  n=z.read('negative-'+key+'.antt').decode().splitlines();p=pos.splitlines()
  must(len(n)==len(p) and sum(x!=y for x,y in zip(n,p))==1,key+' changed more than intended')
  must('TypeMismatch: in `'+name+'`' in z.read('negative-'+key+'.log').decode(),key+' wrong diagnostic')
 must('rejected_field\t1' in z.read('result.tsv').decode(),'negative status')
 print('PASS: exact K32 ZIP, 24 direct reductions, fresh positive checker report, three isolated and rejected alternative equalities.')
if __name__=='__main__':
 verify(base64.b64decode(pathlib.Path(sys.argv[1]).read_bytes()))
