"""Focused identity faults; these fixtures never grant native acceptance."""
import copy
import hashlib
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

import application_local_execution as local
import application_release_capture_identity as capture
import application_split_release_consumer_failure_capture as original_capture
import release_contract


class ReleaseCaptureIdentityControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='otz-release-capture-controls-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve() / 'source'
        self.root.mkdir()
        self.branch = 'otz/original-editor-app-successor-475cf768'
        self.git('init', '-q', '-b', self.branch)
        runner = self.root / 'Tools/OriginalEditor/run_application_framework_acceptance.py'
        runner.parent.mkdir(parents=True)
        runner.write_text('# Identity fixture only; no native execution or acceptance.\n')
        self.git('add', 'Tools/OriginalEditor/run_application_framework_acceptance.py')
        self.git('-c', 'user.name=Identity fixture', '-c', 'user.email=fixture@example.invalid',
                 'commit', '-qm', 'Fixture provenance only')
        self.source = self.git('rev-parse', 'HEAD')
        self.tree = self.git('rev-parse', 'HEAD^{tree}')
        self.host = {'system': 'Darwin', 'architecture': 'arm64', 'hostname': 'fixture-mac'}
        machine = patch.object(local, 'machine_identity', return_value=self.host.copy())
        machine.start()
        self.addCleanup(machine.stop)
        self.evidence = self.root / 'build/release-evidence'
        self.evidence.mkdir(parents=True)
        self.old_path = self.root / 'build/debug/local-execution.json'
        self.old_path.parent.mkdir()
        self.old_record = {'schema': local.SCHEMA, 'repository': local.REPOSITORY,
            'execution_id': 'local-11111111-2222-4333-8444-555555555555',
            'source_sha': self.source, 'source_tree': self.tree, 'head_branch': self.branch,
            'root': str(self.root), 'host': self.host,
            'runner_sha256': local.sha(runner), 'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
        self.write(self.old_path, self.old_record)
        environment = {key: value for key, value in os.environ.items()
                       if not key.startswith(('OTZARIA_', 'GITHUB_'))}
        environment.update(OTZARIA_LOCAL_EXECUTION=str(self.old_path),
                           OTZARIA_LOCAL_EXECUTION_SHA256=local.sha(self.old_path))
        self.env_patch = patch.dict(os.environ, environment, clear=True)
        self.env_patch.start()
        self.addCleanup(self.env_patch.stop)
        self.before = {'execution_identity': local.current_identity()}
        self.previous = {key: os.environ[key] for key in capture.KEYS}
        self.control = {'sha': '2' * 40, 'tree': '3' * 40, 'root': '/fixture/control',
                        'files': {'fixture.py': {'sha256': '4' * 64, 'bytes': 1}}}
        self.execution = {'schema': release_contract.SCHEMA, 'repository': local.REPOSITORY,
            'execution_id': 'local-aaaaaaaa-bbbb-4ccc-8ddd-eeeeeeeeeeee',
            'source_sha': self.source, 'source_tree': self.tree, 'root': str(self.root),
            'control_sha': self.control['sha'], 'control_tree': self.control['tree'],
            'control_root': self.control['root'], 'control_files': self.control['files'],
            'platform': 'iphonesimulator', 'configuration': release_contract.CONFIGURATION,
            'host': self.host, 'owner': 'fixture-only-not-native-acceptance',
            'started_at': '2026-12-08T00:00:00+00:00', 'evidence_root': str(self.evidence),
            'work_root': str(self.root / 'build/release-work'),
            'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE'}
        self.descriptor = self.evidence / 'release-execution.json'
        self.write(self.descriptor, self.execution)
        self.preflight = {'status': 'PREFLIGHT_PASS_UI_NOT_RUN', 'platform': 'iphonesimulator',
            'source_sha': self.source, 'run_id': self.execution['execution_id'], 'run_attempt': '1',
            'selected': {'ipad': {'udid': '01234567-89AB-4CDE-8F01-23456789ABCD',
                'name': 'OriginalEditor-Release-' + self.execution['execution_id'] + '-ipad'}}}

    def git(self, *args):
        return subprocess.check_output(['git', '-C', str(self.root), *args], text=True,
                                       stderr=subprocess.STDOUT).strip()

    def write(self, path, value):
        path.write_text(json.dumps(value, indent=2, sort_keys=True) + '\n')

    def scope(self):
        return capture.capture_identity(self.root, self.evidence, self.execution,
                                        self.descriptor, self.control, self.preflight, self.before)

    def assert_original_restored(self):
        self.assertEqual({key: os.environ[key] for key in capture.KEYS}, self.previous)
        self.assertEqual(local.current_identity(), self.before['execution_identity'])

    def test_distinct_release_owner_uses_original_reader_and_restores_debug_owner(self):
        debug_bytes = self.old_path.read_bytes()
        with self.scope() as binding:
            identity = local.current_identity()
            self.assertEqual(identity['run_id'], self.execution['execution_id'])
            self.assertNotEqual(identity['run_id'], self.before['execution_identity']['run_id'])
            self.assertEqual(identity['source_sha'], self.source)
            self.assertEqual(identity['local_execution']['purpose'], capture.PURPOSE)
            self.assertEqual(binding['acceptance'], 'PROVENANCE_ONLY_NOT_ACCEPTANCE')
            self.assertEqual(binding['scope'], 'actual_resource_runs_only')
            original_capture.validate_producer({key: self.preflight[key]
                                                for key in ('source_sha', 'run_id', 'run_attempt')})
        self.assert_original_restored()
        self.assertEqual(self.old_path.read_bytes(), debug_bytes)

    def test_runtime_failure_restores_owner_and_preserves_primary_error(self):
        with self.assertRaisesRegex(RuntimeError, 'real runtime failure'):
            with self.scope():
                raise RuntimeError('real runtime failure')
        self.assert_original_restored()

    def test_original_capture_rejects_wrong_uuid_inside_scope(self):
        with self.scope():
            with self.assertRaisesRegex(RuntimeError, 'actual local producer'):
                original_capture.validate_producer({
                    'source_sha': self.source, 'run_id': self.old_record['execution_id'], 'run_attempt': '1'})
        self.assert_original_restored()

    def test_different_preflight_source_rejected(self):
        self.preflight['source_sha'] = '0' * 40
        with self.assertRaisesRegex(RuntimeError, 'preflight source'):
            with self.scope():
                self.fail('Wrong source entered runtime')
        self.assert_original_restored()

    def test_different_release_uuid_rejected(self):
        self.preflight['run_id'] = self.old_record['execution_id']
        with self.assertRaisesRegex(RuntimeError, 'preflight source'):
            with self.scope():
                self.fail('Wrong UUID entered runtime')
        self.assert_original_restored()

    def test_release_cannot_borrow_debug_uuid(self):
        self.execution['execution_id'] = self.old_record['execution_id']
        self.write(self.descriptor, self.execution)
        self.preflight['run_id'] = self.execution['execution_id']
        self.preflight['selected']['ipad']['name'] = 'OriginalEditor-Release-' + self.execution['execution_id'] + '-ipad'
        with self.assertRaisesRegex(RuntimeError, 'qualified Debug ABI owner'):
            with self.scope():
                self.fail('Debug UUID borrowed')
        self.assert_original_restored()

    def test_actual_machine_mismatch_rejected(self):
        self.execution['host'] = dict(self.host, hostname='different-machine')
        self.write(self.descriptor, self.execution)
        with self.assertRaisesRegex(RuntimeError, 'actual machine'):
            with self.scope():
                self.fail('Different machine accepted')
        self.assert_original_restored()

    def test_execution_source_and_tree_mismatches_rejected(self):
        for key in ('source_sha', 'source_tree'):
            with self.subTest(key=key):
                previous = self.execution[key]
                self.execution[key] = '0' * 40
                self.write(self.descriptor, self.execution)
                with self.assertRaisesRegex(RuntimeError, 'source/control/platform'):
                    with self.scope():
                        self.fail('Different source accepted')
                self.execution[key] = previous
                self.write(self.descriptor, self.execution)
        self.assert_original_restored()

    def test_descriptor_bytes_mismatch_rejected(self):
        changed = dict(self.execution, owner='changed-after-creation')
        self.write(self.descriptor, changed)
        with self.assertRaisesRegex(RuntimeError, 'actual owned execution'):
            with self.scope():
                self.fail('Changed descriptor accepted')
        self.assert_original_restored()

    def test_debug_descriptor_digest_mismatch_rejected(self):
        os.environ[capture.KEYS[1]] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'descriptor bytes differ'):
            with self.scope():
                self.fail('Bad original digest accepted')
        self.assertEqual(os.environ[capture.KEYS[0]], self.previous[capture.KEYS[0]])
        self.assertEqual(os.environ[capture.KEYS[1]], '0' * 64)

    def test_current_capture_digest_mismatch_rejected_and_owner_restored(self):
        with self.assertRaisesRegex(ValueError, 'descriptor bytes differ'):
            with self.scope():
                os.environ[capture.KEYS[1]] = '0' * 64
                original_capture.validate_producer({key: self.preflight[key]
                                                    for key in ('source_sha', 'run_id', 'run_attempt')})
        self.assert_original_restored()

    def test_unqualified_branch_rejected(self):
        self.git('branch', '-m', 'fixture/unqualified-branch')
        with self.assertRaisesRegex(ValueError, 'source or branch differs'):
            with self.scope():
                self.fail('Unqualified branch accepted')
        self.assertEqual({key: os.environ[key] for key in capture.KEYS}, self.previous)

    def test_wrong_simulator_name_and_uuid_rejected(self):
        selected = self.preflight['selected']['ipad']
        saved = dict(selected)
        for key, value in [('name', 'Pinkha-UI27-' + self.execution['execution_id'] + '-ipad'),
                           ('udid', 'not-a-uuid')]:
            with self.subTest(key=key):
                selected[key] = value
                with self.assertRaises((RuntimeError, ValueError)):
                    with self.scope():
                        self.fail('Unowned simulator accepted')
                selected.update(saved)
        self.assert_original_restored()

    def test_mixed_hosted_identity_rejected(self):
        os.environ['GITHUB_RUN_ID'] = '123456'
        with self.assertRaisesRegex(ValueError, 'cannot be mixed'):
            with self.scope():
                self.fail('Hosted identity accepted')
        self.assertEqual({key: os.environ[key] for key in capture.KEYS}, self.previous)

    def test_aliased_release_descriptor_rejected(self):
        moved = self.evidence / 'saved-release-execution.json'
        self.descriptor.rename(moved)
        self.descriptor.symlink_to(moved)
        with self.assertRaisesRegex(RuntimeError, 'actual owned execution'):
            with self.scope():
                self.fail('Aliased descriptor accepted')
        self.assert_original_restored()

    def test_original_capture_predicates_are_exact_except_application_reader(self):
        root = Path(__file__).resolve().parents[3]
        original = subprocess.check_output(['git', '--no-replace-objects', '-C', str(root), 'show',
            '4a8049283c41cd72d08f22b66b58f0c2066b0c02:Tools/OriginalEditor/HostedRelease/release_consumer_failure_capture.py'])
        old = b'from local_execution import current_identity'
        new = b'from application_local_execution import current_identity'
        self.assertEqual(original.count(old), 1)
        self.assertEqual(Path(original_capture.__file__).read_bytes(), original.replace(old, new, 1))


if __name__ == '__main__':
    unittest.main()
