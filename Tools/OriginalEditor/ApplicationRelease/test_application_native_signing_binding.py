"""Only the current native marker and the one failed continuation boundary."""
import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from application_native_source_identity import bound_file
from application_postbuild_predecessor import PIN,validate_failure
class NativeInputTests(unittest.TestCase):
 def setUp(self):
  self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name).resolve();self.p=self.root/'installation.json';self.p.write_bytes(b'actual installation')
  self.expected={'bytes':self.p.stat().st_size,'sha256':hashlib.sha256(self.p.read_bytes()).hexdigest()}
 def tearDown(self):self.temp.cleanup()
 def check(self):return bound_file(self.p,self.root,self.expected)
 def test_exact_bytes(self):self.assertEqual(self.check(),b'actual installation')
 def test_missing(self):
  self.p.unlink()
  with self.assertRaises((ValueError,FileNotFoundError)):self.check()
 def test_file_alias(self):
  q=self.root/'actual';self.p.rename(q);self.p.symlink_to(q)
  with self.assertRaises(ValueError):self.check()
 def test_parent_alias(self):
  d=self.root/'directory';d.mkdir();self.p.rename(d/'installation.json');a=self.root/'alias';a.symlink_to(d);self.p=a/'installation.json'
  with self.assertRaises(ValueError):self.check()
 def test_outside_boundary(self):
  boundary=self.root/'boundary';boundary.mkdir()
  with self.assertRaises(ValueError):bound_file(self.p,boundary,self.expected)
 def test_hash_mismatch(self):
  self.expected['sha256']='0'*64
  with self.assertRaises(ValueError):self.check()
 def test_size_mismatch(self):
  self.expected['bytes']+=1
  with self.assertRaises(ValueError):self.check()
class ClosedPredecessorTests(unittest.TestCase):
 def setUp(self):
  self.record=json.loads(PIN.read_bytes());e=Path(self.record['evidence_root'])
  self.execution=json.loads((e/'execution.json').read_bytes());self.post=json.loads((e/'postbuild-execution.json').read_bytes())
 def check(self):validate_failure(self.record,self.execution,self.post)
 def test_actual_closed_failure(self):self.check()
 def test_not_finished(self):
  self.execution.pop('finished_at')
  with self.assertRaises(ValueError):self.check()
 def test_cannot_relabel_failure(self):
  self.execution['status']='PASS'
  with self.assertRaises(ValueError):self.check()
 def test_unknown_uuid(self):
  self.record['execution_id']='local-00000000-0000-0000-0000-000000000000'
  with self.assertRaises(ValueError):self.check()
 def test_other_failure(self):
  self.execution['error']='another error'
  with self.assertRaises(ValueError):self.check()
 def test_other_controller(self):
  self.record['controller']['sha']='a'*40
  with self.assertRaises(ValueError):self.check()
 def test_consumer_already_started(self):
  self.execution['external_consumer_build']='PASS'
  with self.assertRaises(ValueError):self.check()
if __name__=='__main__':unittest.main(verbosity=2)
