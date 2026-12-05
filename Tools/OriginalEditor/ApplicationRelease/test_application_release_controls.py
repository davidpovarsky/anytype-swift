import copy,json,pathlib,hashlib,unittest
from adaptation_control import verify,reconstruct
from application_source_owner import expected_source
ROOT=pathlib.Path(__file__).resolve().parents[3]
SOURCE=ROOT.parent/"original-editor-producer"
class ApplicationReleaseControls(unittest.TestCase):
 def setUp(self):
  self.manifest=json.loads((pathlib.Path(__file__).parent/"CONTROL_ADAPTATION.json").read_bytes())
 def test_all_original_controls_inverse(self):
  self.assertEqual(len(verify(ROOT)["controls"]),18)
 def test_removed_runtime_assertion_rejected(self):
  name="Tools/OriginalEditor/ApplicationRelease/run_release.py";row=copy.deepcopy(self.manifest["files"][name])
  raw=(ROOT/name).read_bytes().replace(b"require(",b"deleted_require(",1)
  row["current_sha256"]=hashlib.sha256(raw).hexdigest()
  with self.assertRaises(ValueError):reconstruct(raw,row)
 def test_production_surface_cannot_be_reduced(self):
  name="Tools/OriginalEditor/ApplicationRelease/release_surface.py";row=copy.deepcopy(self.manifest["files"][name])
  raw=(ROOT/name).read_bytes().replace(b"== 276",b"== 275")
  self.assertNotEqual(raw,(ROOT/name).read_bytes());row["current_sha256"]=hashlib.sha256(raw).hexdigest()
  with self.assertRaises(ValueError):reconstruct(raw,row)
 def test_debug_absence_cannot_be_relaxed(self):
  name="Tools/OriginalEditor/ApplicationRelease/release_surface.py";row=copy.deepcopy(self.manifest["files"][name])
  raw=(ROOT/name).read_bytes().replace(b"== 22",b">= 0")
  self.assertNotEqual(raw,(ROOT/name).read_bytes());row["current_sha256"]=hashlib.sha256(raw).hexdigest()
  with self.assertRaises(ValueError):reconstruct(raw,row)
 def snapshot(self):
  before=json.loads((SOURCE/"build/application50b-debug01-evidence/source-before.json").read_bytes())
  assistant=before["assistant_dependency_source"]
  return {"revision":assistant["hanlin_source"],"applicationSDK":assistant["application_sdk"]}
 def test_original_current_source_binding(self):
  self.assertEqual(expected_source(SOURCE,self.snapshot())["revision"],"50b69740252c519d46a46ec0e766b17cf25c8064")
 def test_historical_sdk_not_relabelled(self):
  s=self.snapshot();s["revision"]="9bcdecfc829d446a773a78b249e894e204b1bcaa"
  with self.assertRaises(ValueError):expected_source(SOURCE,s)
 def test_package_mode_not_application_mode(self):
  s=self.snapshot();s["applicationSDK"]["mode"]="packages-v1"
  with self.assertRaises(ValueError):expected_source(SOURCE,s)
if __name__=="__main__":unittest.main()
