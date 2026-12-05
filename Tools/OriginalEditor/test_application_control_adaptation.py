import copy,hashlib,json,pathlib,unittest
from application_control_adaptation import invert,verify
ROOT=pathlib.Path(__file__).resolve().parents[2]
class Controls(unittest.TestCase):
 def setUp(self):
  self.v=json.loads((ROOT/"Tools/OriginalEditor/ApplicationSDK50b/CONTROL_ADAPTATION.json").read_text())
 def test_complete_original_inverse(self):
  self.assertEqual(verify(ROOT)["status"],"PASS_EXACT_ORIGINAL_CONTROL_INVERSE")
 def test_assertion_removal_rejected(self):
  for name,row in self.v["files"].items():
   raw=(ROOT/name).read_bytes()
   altered=raw.replace(b"require(",b"ignored_require(",1)
   self.assertNotEqual(raw,altered)
   with self.assertRaises(ValueError):invert(altered,row)
 def test_even_rehashed_assertion_removal_rejected(self):
  name="Tools/OriginalEditor/run_application_framework_acceptance.py";row=copy.deepcopy(self.v["files"][name])
  raw=(ROOT/name).read_bytes().replace(b"require(",b"ignored_require(",1)
  row["adapted_sha256"]=hashlib.sha256(raw).hexdigest()
  with self.assertRaises(ValueError):invert(raw,row)
 def test_unreviewed_inverse_rejected(self):
  name="Tools/OriginalEditor/run_application_framework_acceptance.py";row=copy.deepcopy(self.v["files"][name])
  row["edits"][0]["before"]+=" # changed original assertion owner"
  with self.assertRaises(ValueError):invert((ROOT/name).read_bytes(),row)
 def test_historical_identity_relabel_rejected(self):
  name="Tools/OriginalEditor/application_local_execution.py";row=self.v["files"][name]
  with self.assertRaises(ValueError):invert((ROOT/name).read_bytes().replace(b"local-mac",b"github-actions"),row)
if __name__=="__main__":unittest.main()
