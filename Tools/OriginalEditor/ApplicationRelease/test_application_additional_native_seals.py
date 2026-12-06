"""Closed metadata controls for the two actual original export seals and E4/E3."""
import copy,json,unittest
from pathlib import Path
from application_additional_native_seals import read_profiles,source_identity,fat_layout
from application_postbuild_predecessor import PIN,validate_failure
P=Path('/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer')
PRODUCTS=P/'build/application50b-debug02-work/producer-derived/Build/Products/Debug-Anytype-iphonesimulator'
class NativeProfileBoundary(unittest.TestCase):
    def setUp(self):self.contract=read_profiles()
    def test_actual_original_sources(self):
        self.assertEqual(set(source_identity(P,self.contract,PRODUCTS)['sources']),{'TNSWidgets.framework','llama.framework'})
    def test_other_application_source_refused(self):
        self.contract['source_revision']='0'*40
        with self.assertRaises(ValueError):source_identity(P,self.contract,PRODUCTS)
    def test_unknown_framework_refused(self):
        self.contract['profiles']['Unknown.framework']=self.contract['profiles']['TNSWidgets.framework']
        with self.assertRaises(ValueError):source_identity(P,self.contract,PRODUCTS)
    def test_other_original_lock_refused(self):
        self.contract['original_lock_sha256']='0'*64
        with self.assertRaises(ValueError):source_identity(P,self.contract,PRODUCTS)
    def test_both_original_tns_signatures_are_required(self):
        p=copy.deepcopy(self.contract['profiles']['TNSWidgets.framework']);p['architectures'][0]['signature_absent']=True
        with self.assertRaises(ValueError):fat_layout((PRODUCTS/'TNSWidgets.framework/TNSWidgets').read_bytes(),p,original=True)
    def test_original_unsigned_llama_x86_is_explicit(self):
        p=copy.deepcopy(self.contract['profiles']['llama.framework']);p['architectures'][0]['signature_absent']=False
        with self.assertRaises(ValueError):fat_layout((PRODUCTS/'llama.framework/llama').read_bytes(),p,original=True)
    def test_different_pinned_binary_refused(self):
        p=self.contract['profiles']['TNSWidgets.framework'];raw=bytearray((PRODUCTS/'TNSWidgets.framework/TNSWidgets').read_bytes());raw[-1]^=1
        with self.assertRaises(ValueError):fat_layout(bytes(raw),p,original=True)
class ClosedFailureChain(unittest.TestCase):
    def setUp(self):
        self.record=json.loads(PIN.read_bytes());e=Path(self.record['evidence_root'])
        self.execution=json.loads((e/'execution.json').read_bytes());self.postbuild=json.loads((e/'postbuild-execution.json').read_bytes())
    def check(self):validate_failure(self.record,self.execution,self.postbuild)
    def test_actual_e4_and_e3_chain(self):self.check()
    def test_failed_e4_cannot_be_relabelled(self):
        self.execution['status']='PASS'
        with self.assertRaises(ValueError):self.check()
    def test_previous_e3_cannot_be_omitted(self):
        self.record.pop('previous_predecessor')
        with self.assertRaises(ValueError):self.check()
    def test_original_compiler_cannot_be_reowned(self):
        self.execution['execution_identity']=copy.deepcopy(self.execution['execution_identity']);self.execution['execution_identity']['run_id']='local-00000000-0000-0000-0000-000000000000'
        with self.assertRaises(ValueError):self.check()
    def test_failed_signature_cannot_credit_consumer(self):
        self.execution['external_consumer_build']='PASS'
        with self.assertRaises(ValueError):self.check()
if __name__=='__main__':unittest.main(verbosity=2)
