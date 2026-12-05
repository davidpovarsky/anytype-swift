import copy,hashlib,json,pathlib,tempfile,types,unittest
from archived_packet_inputs import retained_archived_roles
CONTROL=pathlib.Path(__file__).resolve().parents[3]
SOURCE=CONTROL.parent/"original-editor-producer"
class ArchivedReleasePacketControls(unittest.TestCase):
 def setUp(self):
  self.tmp=tempfile.TemporaryDirectory(prefix="archived-release-control-")
  self.root=pathlib.Path(self.tmp.name).resolve();self.evidence=self.root/"build/release";self.evidence.mkdir(parents=True)
  state=SOURCE/"Tools/OriginalEditor/ApplicationSDK50b/source-transition.json";target=self.root/state.relative_to(SOURCE)
  target.parent.mkdir(parents=True);target.write_bytes(state.read_bytes())
  def copy_actual(relative,name):
   path=self.root/"build"/name;path.write_bytes((SOURCE/relative).read_bytes());return path
  self.before=copy_actual("build/application50b-debug01-evidence/source-before.json","before.json")
  self.abi=copy_actual("build/application50b-debug01-evidence/original-native-adoption.json","abi.json")
  self.component=copy_actual("docs/otzaria-integration/20261205-original-editor-application50b/ORIGINAL-NATIVE-COMPONENT.json","component.json")
  self.heart=json.loads((SOURCE/"build/application50b-debug01-evidence/import-abi-before.json").read_bytes())
  self.observation={"schema":"otzaria.archived-native-application-verification/1",
    "status":"CURRENT_ORIGINAL_ARCHIVED_NATIVE_VERIFIER_PASS","returncode":0,
    "producer_source_sha":json.loads(self.before.read_bytes())["head_sha"],
    "source_observation_sha256":self.sha(self.before),"abi_sha256":self.sha(self.abi),
    "component_sha256":self.sha(self.component),"observed_heart":self.heart,
    "source_unchanged":True,"new_native_tests":0,"new_sdk_or_ui_credit":False,
    "test_fixture_only":True}
  self.obs=self.root/"build/observation-fixture.json";self.write_obs()
  self.args=types.SimpleNamespace(root=self.root,evidence=self.evidence,abi_source_before=self.before,
    abi_receipt=self.abi,abi_sha256=self.sha(self.abi),archived_component=self.component,archived_verification=self.obs)
  self.receipt={"source_sha":self.observation["producer_source_sha"],"heart":self.heart}
 def tearDown(self):self.tmp.cleanup()
 def sha(self,p):return hashlib.sha256(p.read_bytes()).hexdigest()
 def write_obs(self):self.obs.write_text(json.dumps(self.observation))
 def test_exact_component_and_observation_bytes_preserved(self):
  roles=retained_archived_roles(self.args,self.receipt)
  self.assertEqual(set(roles),{"abi_archived_component","abi_archived_verification"})
  self.assertEqual(roles["abi_archived_component"].read_bytes(),self.component.read_bytes())
  self.assertEqual(roles["abi_archived_verification"].read_bytes(),self.obs.read_bytes())
 def test_foreign_current_source_refused(self):
  self.observation["producer_source_sha"]="0"*40;self.write_obs()
  with self.assertRaises(RuntimeError):retained_archived_roles(self.args,self.receipt)
 def test_native_transport_cannot_grant_sdk_credit(self):
  self.observation["new_sdk_or_ui_credit"]=True;self.write_obs()
  with self.assertRaises(RuntimeError):retained_archived_roles(self.args,self.receipt)
 def test_release_uuid_cannot_replace_debug_owner_even_with_new_hash(self):
  abi=json.loads(self.abi.read_bytes());abi["consumer_execution_sha256"]="0"*64
  self.abi.write_text(json.dumps(abi));self.args.abi_sha256=self.sha(self.abi)
  self.observation["abi_sha256"]=self.sha(self.abi);self.write_obs()
  with self.assertRaises(RuntimeError):retained_archived_roles(self.args,self.receipt)
 def test_modified_original_component_refused(self):
  value=json.loads(self.component.read_bytes());value["native_run_id"]="1"
  self.component.write_text(json.dumps(value))
  with self.assertRaises(RuntimeError):retained_archived_roles(self.args,self.receipt)
 def test_existing_owned_receipt_is_not_overwritten(self):
  retained_archived_roles(self.args,self.receipt)
  with self.assertRaises(RuntimeError):retained_archived_roles(self.args,self.receipt)
if __name__=="__main__":unittest.main()
