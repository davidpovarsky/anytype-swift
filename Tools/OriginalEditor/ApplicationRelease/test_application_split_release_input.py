"""Fault controls for carrying actual split Debug provenance into Release.

These fixtures exercise file and identity rejection. They are not SDK,
compiler, signature, runtime or App Store acceptance.
"""
import copy
import json
from pathlib import Path
import tempfile
import unittest
import uuid

import application_split_admission as admission
import application_split_transport as transport


class ReleaseSplitInputControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name).resolve()
        contract = {
            'schema': transport.SCHEMA, 'repository': transport.REPOSITORY,
            'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE',
            'configuration': 'Debug-Anytype', 'platform': 'iphonesimulator',
            'source': {'sha': 'a' * 40, 'tree': 'b' * 40, 'branch': 'otz/fixture-source'},
            'controller': {'sha': 'c' * 40, 'tree': 'd' * 40, 'files': {
                'Tools/OriginalEditor/ApplicationRelease/run_application_split_compiler.py':
                    {'bytes': 123, 'sha256': 'e' * 64}}},
        }
        for role in ('compiler', 'consumer'):
            root = self.base / role
            evidence = root / 'build/evidence'
            evidence.mkdir(parents=True)
            contract[role] = {
                'execution_id': 'local-' + str(uuid.uuid4()),
                'host': {'system': 'Darwin', 'architecture': 'arm64', 'hostname': 'fixture-' + role},
                'root': str(root), 'work': str(root / 'build/work'), 'evidence': str(evidence),
            }
        owner = contract['compiler']
        local = {
            'source_sha': contract['source']['sha'], 'source_tree': contract['source']['tree'],
            'head_branch': contract['source']['branch'], 'root': owner['root'],
            'work_root': owner['work'], 'evidence_root': owner['evidence'],
            'execution_id': owner['execution_id'], 'host': owner['host'],
        }
        identity = {
            'source_sha': contract['source']['sha'], 'producer_kind': 'local-mac',
            'run_id': owner['execution_id'], 'run_attempt': '1',
            'local_execution': local, 'local_execution_sha256': 'f' * 64,
        }
        self.before = {'head_sha': contract['source']['sha'], 'run_id': owner['execution_id'],
                       'execution_identity': identity}
        before_path = Path(owner['evidence']) / 'source-before.json'
        transport.write_new(before_path, self.before)
        controller = {**contract['controller'], 'root': str(self.base / 'control')}
        self.handoff = {
            'schema': transport.SCHEMA, 'status': 'COMPILER_EXPORT_READY_RUNTIME_NOT_RUN',
            'contract_sha256': transport.canonical(contract), 'compiler': owner,
            'intended_consumer': contract['consumer'], 'source': contract['source'],
            'controller': controller, 'compiled_owner': identity,
            'source_before_sha256': transport.digest(before_path), 'native_stageb_qualified': False,
        }
        self.handoff_path = Path(owner['evidence']) / 'compiler-handoff.json'
        transport.write_new(self.handoff_path, self.handoff)
        observations = [{'language': lang, 'status': 'ACTUAL_IMPORT_LINK_RESOURCE_RUNTIME_PASS'}
                        for lang in ('en', 'he')]
        result = {
            'schema': transport.SCHEMA, 'status': 'CONSUMER_RUNTIME_PASS_COMPILER_FINALIZATION_REQUIRED',
            'contract_sha256': transport.canonical(contract), 'compiler': owner,
            'consumer': contract['consumer'], 'handoff_sha256': transport.canonical(self.handoff),
            'native_stageb_qualified': False, 'external_consumer_build': 'PASS',
            'signature_verified': True, 'cleanup_complete': True,
            'verified_runtime_observations': observations,
        }
        runner = 'Tools/OriginalEditor/ApplicationRelease/run_application_split_compiler.py'
        self.q = {
            'status': 'ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS',
            'phase': 'COMPLETE', 'source_sha': self.before['head_sha'], 'control_sha': controller['sha'],
            'execution_identity': identity, 'original_framework_build': 'PASS',
            'external_consumer_build': 'PASS', 'verified_runtime_observations': observations,
            'execution_control': {
                'schema': transport.SCHEMA, 'source_sha': self.before['head_sha'],
                'controller': {'repository': contract['repository'], **controller},
                'actual_runner': {'path': runner, 'sha256': 'e' * 64},
                'actual_runtime_assertions_removed': False, 'native_abi_verifiers_changed': False,
            },
            'retained_signed_consumer': {
                'framework_producer': identity,
                'consumer_producer': {
                    'producer_kind': 'local-mac', 'source_sha': self.before['head_sha'],
                    'run_id': contract['consumer']['execution_id'],
                    'local_execution': {
                        'schema': transport.SCHEMA, 'role': 'consumer',
                        'host': contract['consumer']['host'],
                        'execution_id': contract['consumer']['execution_id'],
                        'source': copy.deepcopy(contract['source']),
                        'compiler': copy.deepcopy(contract['compiler']),
                        'consumer': copy.deepcopy(contract['consumer']),
                        'contract_sha256': transport.canonical(contract),
                        'handoff_sha256': transport.canonical(self.handoff),
                    },
                },
            },
            'split_host_execution': {
                'schema': transport.SCHEMA, 'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE',
                'compiler_physical_identity_transferred': False, 'contract': contract,
                'compiler': owner, 'consumer': contract['consumer'],
                'finalization_host': owner['host'],
                'compiler_handoff_sha256': transport.digest(self.handoff_path),
                'consumer_receipt': result,
            },
        }

        result['retained_signed_consumer'] = copy.deepcopy(self.q['retained_signed_consumer'])
        result['execution_identity'] = copy.deepcopy(self.q['retained_signed_consumer']['consumer_producer'])
        result['split_execution'] = copy.deepcopy(result['execution_identity']['local_execution'])

    def tearDown(self):
        self.temp.cleanup()

    def verify(self, q=None, before=None):
        return admission.verify_release_debug_split(
            self.q if q is None else q, self.before if before is None else before)

    def test_complete_fixture_carries_distinct_owners_without_new_acceptance(self):
        result = self.verify()
        self.assertEqual(result['status'], 'ORIGINAL_COMPLETED_SPLIT_DEBUG_INPUT_VERIFIED')
        self.assertNotEqual(result['compiler']['execution_id'], result['consumer']['execution_id'])
        self.assertFalse(result['new_native_or_release_acceptance'])

    def test_missing_or_historical_protocol_is_rejected(self):
        for mutate in (lambda q: q.pop('split_host_execution'),
                       lambda q: q['split_host_execution'].update(schema='historical-debug')):
            q = copy.deepcopy(self.q)
            mutate(q)
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                self.verify(q)

    def test_source_or_producer_substitution_is_rejected(self):
        for mutate in (
            lambda q: q.update(source_sha='0' * 40),
            lambda q: q['split_host_execution']['contract']['source'].update(branch='other'),
            lambda q: q['split_host_execution'].update(finalization_host={'system': 'Darwin'}),
            lambda q: q['split_host_execution']['consumer'].update(execution_id='local-' + str(uuid.uuid4())),
        ):
            q = copy.deepcopy(self.q)
            mutate(q)
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                self.verify(q)

    def test_incomplete_real_gates_cannot_be_promoted_to_release(self):
        for mutate in (
            lambda q: q.update(phase='WAITING_EXTERNAL_CONSUMER'),
            lambda q: q.update(original_framework_build='NOT_RUN'),
            lambda q: q['split_host_execution']['consumer_receipt'].update(cleanup_complete=False),
            lambda q: q['split_host_execution']['consumer_receipt'].update(signature_verified=False),
            lambda q: q['split_host_execution']['consumer_receipt'].update(external_consumer_build='NOT_RUN'),
            lambda q: q['split_host_execution'].update(compiler_physical_identity_transferred=True),
        ):
            q = copy.deepcopy(self.q)
            mutate(q)
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                self.verify(q)

    def test_both_original_language_observations_remain_mandatory(self):
        q = copy.deepcopy(self.q)
        q['split_host_execution']['consumer_receipt']['verified_runtime_observations'] = [
            {'language': 'en', 'status': 'ACTUAL_IMPORT_LINK_RESOURCE_RUNTIME_PASS'}]
        with self.assertRaises(ValueError):
            self.verify(q)
        q = copy.deepcopy(self.q)
        q['verified_runtime_observations'] = []
        with self.assertRaises(ValueError):
            self.verify(q)

    def test_changed_handoff_or_source_observation_bytes_are_rejected(self):
        self.handoff_path.write_bytes(self.handoff_path.read_bytes() + b' ')
        with self.assertRaises(ValueError):
            self.verify()
        self.q['split_host_execution']['compiler_handoff_sha256'] = transport.digest(self.handoff_path)
        source = Path(self.q['split_host_execution']['compiler']['evidence']) / 'source-before.json'
        source.write_text('{}')
        with self.assertRaises(ValueError):
            self.verify()

    def test_aliased_handoff_is_rejected(self):
        retained = self.handoff_path.with_name('retained-handoff.json')
        self.handoff_path.rename(retained)
        self.handoff_path.symlink_to(retained)
        with self.assertRaises(ValueError):
            self.verify()

    def test_controller_or_actual_dispatch_substitution_is_rejected(self):
        for mutate in (
            lambda q: q.update(control_sha='0' * 40),
            lambda q: q['execution_control']['actual_runner'].update(sha256='0' * 64),
            lambda q: q['execution_control'].update(actual_runtime_assertions_removed=True),
            lambda q: q['execution_control'].update(native_abi_verifiers_changed=True),
        ):
            q = copy.deepcopy(self.q)
            mutate(q)
            with self.subTest(mutation=mutate), self.assertRaises(ValueError):
                self.verify(q)

    def test_signed_consumer_cannot_borrow_compiler_identity(self):
        q = copy.deepcopy(self.q)
        q['retained_signed_consumer']['consumer_producer'] = q['execution_identity']
        with self.assertRaises(ValueError):
            self.verify(q)

    def test_retained_record_and_consumer_local_paths_cannot_drift(self):
        q = copy.deepcopy(self.q)
        q['retained_signed_consumer']['artifact'] = 'unreturned'
        with self.assertRaises(ValueError):
            self.verify(q)
        for path, value in (
            (('consumer', 'root'), '/tmp/other-consumer'),
            (('consumer', 'work'), '/tmp/other-work'),
            (('consumer', 'evidence'), '/tmp/other-evidence'),
            (('execution_id',), 'local-' + str(uuid.uuid4())),
            (('source', 'sha'), '0' * 40),
            (('source', 'tree'), '0' * 40),
            (('source', 'branch'), 'other-branch'),
            (('contract_sha256',), '0' * 64),
            (('handoff_sha256',), '0' * 64),
        ):
            q = copy.deepcopy(self.q)
            local = q['retained_signed_consumer']['consumer_producer']['local_execution']
            target = local
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            result = q['split_host_execution']['consumer_receipt']
            result['retained_signed_consumer'] = copy.deepcopy(q['retained_signed_consumer'])
            result['execution_identity'] = copy.deepcopy(q['retained_signed_consumer']['consumer_producer'])
            result['split_execution'] = copy.deepcopy(local)
            with self.subTest(field=path), self.assertRaises(ValueError):
                self.verify(q)
        for field in ('execution_identity', 'split_execution'):
            q = copy.deepcopy(self.q)
            q['split_host_execution']['consumer_receipt'][field] = {}
            with self.subTest(returned_field=field), self.assertRaises(ValueError):
                self.verify(q)

    def test_release_receipt_cannot_replace_original_debug(self):
        q = copy.deepcopy(self.q)
        q['split_host_execution']['contract']['configuration'] = 'Release-Anytype'
        with self.assertRaises(ValueError):
            self.verify(q)


if __name__ == '__main__':
    unittest.main()
