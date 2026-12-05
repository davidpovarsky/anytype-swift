"""Actual-qualification control transport boundaries; no Apple credit."""
import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from archived_packet_inputs import debug_control_binding
class DebugControlTransportControls(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.addCleanup(self.t.cleanup)
        self.path=Path(self.t.name).resolve()/'QUALIFICATION.json'
        self.before={'head_sha':'f34d0ffecf613c1219ac5bab00ae2bde2ca03507','run_id':'local-debug','run_attempt':'1',
          'execution_identity':{'local_execution_sha256':'d'*64,'producer_kind':'local-mac','run_id':'local-debug'}}
        self.value={'status':'ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS','phase':'COMPLETE',
          'source_sha':self.before['head_sha'],'run_id':'local-debug','run_attempt':'1',
          'execution_identity':copy.deepcopy(self.before['execution_identity']),'control_sha':'a'*40,
          'execution_control':{'schema':'otzaria.original-editor.application-debug-control/1',
            'source_sha':self.before['head_sha'],'controller':{'sha':'a'*40},
            'actual_runtime_assertions_removed':False,'native_abi_verifiers_changed':False}}
    def call(self):
        self.path.write_text(json.dumps(self.value))
        return debug_control_binding(self.path,hashlib.sha256(self.path.read_bytes()).hexdigest(),self.before)
    def deny(self):
        with self.assertRaises(RuntimeError):self.call()
    def test_transport_keeps_complete_observation_and_debug_identity(self):
        value=self.call()
        self.assertEqual(value['observation'],self.value['execution_control'])
        self.assertEqual(value['run_id'],'local-debug');self.assertEqual(value['run_attempt'],'1')
        self.assertEqual(set(value),{'source_sha','run_id','run_attempt','local_execution_sha256','observation'})
    def test_unknown_control_schema_denied(self):self.value['execution_control']['schema']='unknown';self.deny()
    def test_control_commit_mismatch_denied(self):self.value['control_sha']='b'*40;self.deny()
    def test_missing_control_both_sides_denied(self):self.value.pop('control_sha');self.value.pop('execution_control');self.deny()
    def test_release_identity_cannot_replace_debug(self):self.value['run_id']='local-release';self.deny()
    def test_different_execution_receipt_denied(self):self.value['execution_identity']['local_execution_sha256']='e'*64;self.deny()
    def test_failed_sdk_cannot_supply_control(self):self.value['status']='FAIL';self.deny()
    def test_changed_native_verifiers_denied(self):self.value['execution_control']['native_abi_verifiers_changed']=True;self.deny()
if __name__=='__main__':unittest.main()
