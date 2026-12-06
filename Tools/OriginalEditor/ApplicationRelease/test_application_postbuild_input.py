"""Focused fail-closed controls for the native02 post-build boundary."""
import copy,hashlib,json,tempfile,unittest
from pathlib import Path
from application_postbuild_input import validate_failed_build,verify_files,prepare_evidence_root,SOURCE,COMPILE_CONTROL
BASE=Path('/Users/m1/builds/otz-integration-sdk-82e3b3e5/original-editor-producer/build/application50b-debug02-evidence')
class BoundaryTests(unittest.TestCase):
    def setUp(self):
        self.execution,self.before,self.after,self.build=[json.loads((BASE/n).read_text()) for n in
          ('execution.json','source-before.json','source-after.json','framework-build.command.json')]
    def check(self):validate_failed_build(self.execution,self.before,self.after,self.build)
    def test_actual_closed_original_compile_boundary(self):self.check()
    def bad(self,key,value,target='execution'):
        getattr(self,target)[key]=value
        with self.assertRaises(ValueError):self.check()
    def test_no_original_failure_relabel(self):self.bad('status','PASS')
    def test_no_runtime_failure_reuse(self):self.bad('phase','ACTUAL_EXTERNAL_RESOURCE_RUNTIME')
    def test_no_different_error_reuse(self):self.bad('error','different')
    def test_no_incomplete_compiler(self):self.bad('original_framework_build','NOT_RUN')
    def test_no_consumer_attempt_replay(self):self.bad('external_consumer_build','PASS')
    def test_no_runtime_observation_replay(self):self.bad('verified_runtime_observations',[{'language':'en'}])
    def test_no_other_controller(self):self.bad('control_sha','a'*40)
    def test_no_non_strict_resolver(self):self.bad('strict_dependency_resolution','PASS')
    def test_no_active_attempt(self):self.bad('finished_at','')
    def test_no_source_change(self):self.bad('head_sha','b'*40,'after')
    def test_no_identity_swap(self):
        self.execution['execution_identity']=copy.deepcopy(self.execution['execution_identity'])
        self.execution['execution_identity']['run_id']='local-00000000-0000-0000-0000-000000000000'
        with self.assertRaises(ValueError):self.check()
    def test_no_failed_compilation(self):self.bad('returncode',65,'build')
    def test_no_boolean_exit_status(self):self.bad('returncode',False,'build')
    def test_no_timeout(self):self.bad('timed_out',True,'build')
    def test_no_different_deadline(self):self.bad('timeout_seconds',3600,'build')
    def test_no_inverted_build_times(self):self.bad('finished_at',self.build['started_at'],'build')
class ImmutableInputTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name).resolve()
        self.e=self.root/'evidence.json';self.g=self.root/'graph.json';self.e.write_bytes(b'original');self.g.write_bytes(b'graph')
        row=lambda p:{'bytes':p.stat().st_size,'sha256':hashlib.sha256(p.read_bytes()).hexdigest()}
        self.anchor={'original_files':{str(self.e):row(self.e)},'compiler_graph_inputs':{str(self.g):{**row(self.g),'mtime_ns':self.g.stat().st_mtime_ns}}}
    def tearDown(self):self.temp.cleanup()
    def test_exact_original_bytes(self):verify_files(self.anchor)
    def test_mutated_evidence(self):
        self.e.write_bytes(b'altered!')
        with self.assertRaises(ValueError):verify_files(self.anchor)
    def test_evidence_symlink(self):
        dest=self.root/'copy';self.e.rename(dest);self.e.symlink_to(dest)
        with self.assertRaises(ValueError):verify_files(self.anchor)
    def test_graph_content_changed(self):
        self.g.write_bytes(b'other')
        with self.assertRaises(ValueError):verify_files(self.anchor)
    def test_graph_mtime_changed(self):
        import os
        st=self.g.stat();os.utime(self.g,ns=(st.st_atime_ns,st.st_mtime_ns+1000))
        with self.assertRaises(ValueError):verify_files(self.anchor)
class RelocatedInputTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name).resolve()
        self.original=self.root/'producer-derived';self.original.mkdir()
        self.graph=self.original/'graph.json';self.graph.write_bytes(b'actual graph')
        self.target=self.root/'producer-derived-preserved'
        self.anchor={'original_work':str(self.root),'original_files':{},'compiler_graph_inputs':{str(self.graph):{
          'bytes':self.graph.stat().st_size,'sha256':hashlib.sha256(self.graph.read_bytes()).hexdigest(),
          'mtime_ns':self.graph.stat().st_mtime_ns}}}
    def tearDown(self):self.temp.cleanup()
    def test_exact_quarantine_preserves_bytes(self):
        self.original.rename(self.target);verify_files(self.anchor,relocated_derived=self.target)
    def test_existing_original_path_cannot_be_ignored(self):
        self.target.mkdir()
        with self.assertRaises(ValueError):verify_files(self.anchor,relocated_derived=self.target)
    def test_foreign_relocation_rejected(self):
        other=self.root/'foreign';self.original.rename(other)
        with self.assertRaises(ValueError):verify_files(self.anchor,relocated_derived=other)
    def test_alias_quarantine_rejected(self):
        other=self.root/'other';self.original.rename(other);self.target.symlink_to(other)
        with self.assertRaises(ValueError):verify_files(self.anchor,relocated_derived=self.target)
    def test_unchanged_bytes_with_changed_mtime_rejected(self):
        import os
        self.original.rename(self.target);p=self.target/'graph.json';st=p.stat();os.utime(p,ns=(st.st_atime_ns,st.st_mtime_ns+1000))
        with self.assertRaises(ValueError):verify_files(self.anchor,relocated_derived=self.target)
class EvidenceRootTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.root=Path(self.temp.name).resolve()
        self.build=self.root/'build';self.build.mkdir()
        self.origin=self.build/'original';self.origin.mkdir()
        self.work=self.build/'work';self.work.mkdir()
        self.new=self.build/'continuation'
        for name in ('execution.json','source-after.json','local-execution.json'):
            (self.origin/name).write_bytes(('immutable '+name).encode())
        self.before={p.name:p.read_bytes() for p in self.origin.iterdir()}
    def tearDown(self):
        self.assertEqual(self.before,{p.name:p.read_bytes() for p in self.origin.iterdir()})
        self.temp.cleanup()
    def test_fresh_direct_physical_directory(self):
        self.assertEqual(prepare_evidence_root(self.root,self.new,self.work,self.origin),self.new)
    def test_original_evidence_refused(self):
        with self.assertRaises(ValueError):prepare_evidence_root(self.root,self.origin,self.work,self.origin)
    def test_existing_empty_evidence_refused(self):
        self.new.mkdir()
        with self.assertRaises(ValueError):prepare_evidence_root(self.root,self.new,self.work,self.origin)
    def test_alias_to_original_refused(self):
        self.new.symlink_to(self.origin)
        with self.assertRaises(ValueError):prepare_evidence_root(self.root,self.new,self.work,self.origin)
    def test_work_overlap_refused(self):
        with self.assertRaises(ValueError):prepare_evidence_root(self.root,self.work,self.work,self.origin)
    def test_nested_output_refused(self):
        with self.assertRaises(ValueError):prepare_evidence_root(self.root,self.work/'nested',self.work,self.origin)
    def test_dotdot_output_refused(self):
        with self.assertRaises(ValueError):prepare_evidence_root(self.root,self.build/'work/../continuation',self.work,self.origin)
    def actual_main_refuses(self,evidence):
        import os,subprocess,sys
        def preserved_state():
            observed={}
            for path in (self.origin,*sorted(self.origin.iterdir())):
                stat=path.stat()
                observed[path.name]={'mtime_ns':stat.st_mtime_ns,'inode':stat.st_ino,
                    'mode':stat.st_mode,'size':stat.st_size,
                    'bytes':path.read_bytes() if path.is_file() else None}
            return observed
        original_state=preserved_state()
        runner=Path(__file__).with_name('run_application_debug_postbuild.py')
        result=subprocess.run([sys.executable,'-B',str(runner),'--root',str(self.root),
          '--evidence',str(evidence),'--work',str(self.work),'--build-evidence',str(self.origin),
          '--compiled-control-root',str(self.root),'--control-root',str(self.root)],
          capture_output=True,text=True,timeout=30)
        self.assertNotEqual(result.returncode,0)
        self.assertIn('Post-build evidence must be fresh, physical, direct and disjoint',result.stderr)
        self.assertEqual(original_state,preserved_state())
        self.assertEqual(self.before,{p.name:p.read_bytes() for p in self.origin.iterdir()})
    def test_actual_main_preserves_original_evidence(self):self.actual_main_refuses(self.origin)
    def test_actual_main_preserves_aliased_original_evidence(self):
        self.new.symlink_to(self.origin);self.actual_main_refuses(self.new)
if __name__=='__main__':unittest.main(verbosity=2)
