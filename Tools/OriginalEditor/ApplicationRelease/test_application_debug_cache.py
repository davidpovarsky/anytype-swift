"""Closed cache-source predicates; synthetic records grant no Apple acceptance."""
import copy,unittest
from application_debug_cache import SOURCE,validate_source_pair
class SameSourceWarmCacheControls(unittest.TestCase):
    def setUp(self):
        self.before={'head_sha':SOURCE,'run_id':'local-old','run_attempt':'1',
            'execution_identity':{'producer_kind':'local-mac','run_id':'local-old'},
            'source_files':{'source.swift':'exact-source'},'source_inputs':{'lock':'79-pins'},
            'original_trees':{'Hanlin':'exact-50b'}}
        self.after=copy.deepcopy(self.before)
        self.current=copy.deepcopy(self.before);self.current['run_id']='local-new'
        self.current['execution_identity']['run_id']='local-new'
        self.execution={'source_sha':SOURCE,'execution_identity':copy.deepcopy(self.before['execution_identity']),
            'status':'FAIL','error':'Missing or ambiguous genuine framework products',
            'original_framework_build':'PASS','external_consumer_build':'NOT_RUN',
            'verified_runtime_observations':[],'strict_dependency_resolution':'PASS_EXACT_COMMITTED_LOCK_UNCHANGED',
            'finished_at':'explicit-synthetic-time'}
        self.build={'returncode':0,'timed_out':False,'timeout_seconds':6000}
    def check(self):validate_source_pair(self.before,self.after,self.current,self.execution,self.build)
    def deny(self):
        with self.assertRaises(ValueError):self.check()
    def test_same_source_new_execution_is_cache_only(self):self.check()
    def test_changed_source_file_denied(self):self.current['source_files']['source.swift']='changed';self.deny()
    def test_changed_lock_denied(self):self.current['source_inputs']['lock']='different';self.deny()
    def test_changed_sdk_tree_denied(self):self.current['original_trees']['Hanlin']='different';self.deny()
    def test_incomplete_final_source_denied(self):self.after['source_files']['source.swift']='changed';self.deny()
    def test_reused_execution_identity_denied(self):self.current=copy.deepcopy(self.before);self.deny()
    def test_different_source_commit_denied(self):self.current['head_sha']='a'*40;self.deny()
    def test_changed_original_owner_denied(self):self.execution['execution_identity']['run_id']='other';self.deny()
    def test_different_original_failure_denied(self):self.execution['error']='different';self.deny()
    def test_claimed_runtime_denied(self):self.execution['verified_runtime_observations']=[{'status':'PASS'}];self.deny()
    def test_compiler_failure_denied(self):self.build['returncode']=65;self.deny()
    def test_compiler_timeout_denied(self):self.build['timed_out']=True;self.deny()
    def test_changed_deadline_denied(self):self.build['timeout_seconds']=7000;self.deny()
    def test_unfinished_owner_denied(self):self.execution['finished_at']=None;self.deny()
    def test_synthetic_github_identity_denied(self):self.current['execution_identity']['producer_kind']='github-actions';self.deny()

class CompilerInputChoiceControls(unittest.TestCase):
    def setUp(self):
        import tempfile
        from pathlib import Path
        from types import SimpleNamespace
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve();self.work=self.root/'build/current';self.work.mkdir(parents=True)
        self.current={'head_sha':SOURCE,'run_id':'explicit-synthetic-current'}
        self.args=SimpleNamespace(compiler_input='fresh',retained_build_evidence=None,retained_derived_data=None)
    def select(self):
        from application_debug_cache import select_compiler_input
        return select_compiler_input(self.root,self.current,self.args,self.work)
    def deny(self):
        with self.assertRaises(ValueError):self.select()
    def test_explicit_fresh_is_only_original_new_derived_input(self):
        path,receipt=self.select()
        self.assertEqual(path,self.work/'producer-derived')
        self.assertFalse(path.exists())
        self.assertFalse(receipt['retained_cache_used'])
        self.assertFalse(receipt['gives_native_or_sdk_acceptance'])
        self.assertTrue(receipt['actual_current_original_build_required'])
    def test_fresh_cannot_borrow_prior_evidence(self):
        self.args.retained_build_evidence=self.root/'prior';self.deny()
    def test_fresh_cannot_borrow_prior_derived(self):
        self.args.retained_derived_data=self.root/'prior';self.deny()
    def test_fresh_rejects_existing_derived(self):
        (self.work/'producer-derived').mkdir();self.deny()
    def test_fresh_rejects_other_source(self):
        self.current['head_sha']='b'*40;self.deny()
    def test_unknown_mode_cannot_fallback(self):
        self.args.compiler_input='automatic';self.deny()
    def test_retained_requires_both_original_inputs(self):
        self.args.compiler_input='retained-same-source';self.deny()
    def test_unowned_work_rejected(self):
        self.work=self.root/'outside';self.work.mkdir();self.deny()

if __name__=='__main__':unittest.main()
