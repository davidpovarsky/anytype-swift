"""Fault controls for carrying actual split Debug provenance into Release.

These fixtures exercise file and identity rejection. They are not SDK,
compiler, signature, runtime or App Store acceptance.
"""
import copy
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import uuid

import application_split_admission as admission
import application_split_transport as transport


class ReleaseSplitInputControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.base = Path(self.temp.name).resolve()
        host = {'system': 'Darwin', 'architecture': 'arm64', 'hostname': 'fixture-mac'}
        machine = patch.object(transport, 'machine_identity', return_value=host)
        machine.start()
        self.addCleanup(machine.stop)
        contract = {
            'execution_mode': 'isolated-single-mac-v1', 'physical_host_independence': False,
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
            (root / '.git').mkdir()
            contract[role] = {
                'execution_id': 'local-' + str(uuid.uuid4()),
                'host': host.copy(),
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
        controller = {'repository': contract['repository'], **contract['controller'],
                      'root': str(self.base / 'control')}
        runner = 'Tools/OriginalEditor/ApplicationRelease/run_application_split_compiler.py'
        execution_control = {
            'schema': transport.SCHEMA, 'source_sha': self.before['head_sha'],
            'controller': copy.deepcopy(controller),
            'actual_runner': {'path': runner, 'sha256': 'e' * 64},
            'actual_runtime_assertions_removed': False, 'native_abi_verifiers_changed': False,
            'retained_cache_grants_acceptance': False,
        }
        self.handoff = {
            'schema': transport.SCHEMA, 'status': 'COMPILER_EXPORT_READY_RUNTIME_NOT_RUN',
            'contract_sha256': transport.canonical(contract), 'compiler': owner,
            'intended_consumer': contract['consumer'], 'source': contract['source'],
            'controller': copy.deepcopy(execution_control), 'compiled_owner': identity,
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
        self.q = {
            'status': 'ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS',
            'phase': 'COMPLETE', 'source_sha': self.before['head_sha'], 'control_sha': controller['sha'],
            'execution_identity': identity, 'original_framework_build': 'PASS',
            'external_consumer_build': 'PASS', 'verified_runtime_observations': observations,
            'execution_control': copy.deepcopy(execution_control),
            'retained_signed_consumer': {
                'framework_producer': identity,
                'consumer_producer': {
                    'producer_kind': 'local-mac', 'source_sha': self.before['head_sha'],
                    'run_id': contract['consumer']['execution_id'],
                    'local_execution': {
                        'schema': transport.SCHEMA, 'role': 'consumer',
                        'host': contract['consumer']['host'],
                        'controller': {k: copy.deepcopy(v) for k, v in controller.items() if k != 'repository'},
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

        self.rebind_returned_fixture(self.q)

    def rebind_returned_fixture(self, q):
        # Match the original producer's split between exported receipt and proof.
        split = q['split_host_execution']
        result = split['consumer_receipt']
        retained = q['retained_signed_consumer']
        consumer = retained['consumer_producer']
        descriptor = consumer['local_execution']
        returned = Path(split['contract']['compiler']['work']) / 'returned-consumer'
        proof = returned / 'proof'
        proof.mkdir(parents=True, exist_ok=True)
        def write(path, value):
            path.write_text(json.dumps(value, sort_keys=True, indent=2) + '\n')
        write(proof / 'split-execution.json', descriptor)
        consumer['local_execution_sha256'] = transport.digest(proof / 'split-execution.json')
        result['retained_signed_consumer'] = copy.deepcopy(retained)
        executed = {k: copy.deepcopy(v) for k, v in result.items()
                    if k not in ('proof_files', 'execution_sha256')}
        executed['execution_identity'] = copy.deepcopy(consumer)
        executed['split_execution'] = copy.deepcopy(descriptor)
        write(proof / 'execution.json', executed)
        result['execution_sha256'] = transport.digest(proof / 'execution.json')
        result['proof_files'] = {
            name: {'bytes': (proof / name).stat().st_size, 'sha256': transport.digest(proof / name)}
            for name in ('execution.json', 'split-execution.json')}
        write(returned / 'consumer-result.json', result)
        split['consumer_result_sha256'] = transport.digest(returned / 'consumer-result.json')
        split['consumer_execution'] = copy.deepcopy(descriptor)
        self.returned = returned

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

    def test_nested_original_controller_and_full_observation_cannot_drift(self):
        runner = 'Tools/OriginalEditor/ApplicationRelease/run_application_split_compiler.py'
        for mutate in (
            lambda q: q['execution_control']['controller'].update(repository='different/repository'),
            lambda q: q['execution_control']['controller'].update(root='/different/retained-controller'),
            lambda q: q['execution_control']['controller'].update(sha='0' * 40),
            lambda q: q['execution_control']['controller'].update(tree='0' * 40),
            lambda q: q['execution_control']['controller']['files'][runner].update(sha256='0' * 64),
            lambda q: q['execution_control']['controller']['files'][runner].update(bytes=0),
            lambda q: q['execution_control'].update(retained_cache_grants_acceptance=True),
            lambda q: q['execution_control'].update(unrecorded_controller_claim=True),
        ):
            q = copy.deepcopy(self.q)
            mutate(q)
            with self.subTest(mutation=mutate), self.assertRaisesRegex(ValueError, 'original qualified controller'):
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
            (('controller', 'sha'), '0' * 40),
            (('controller', 'root'), '/tmp/other-controller'),
            (('contract_sha256',), '0' * 64),
            (('handoff_sha256',), '0' * 64),
        ):
            q = copy.deepcopy(self.q)
            local = q['retained_signed_consumer']['consumer_producer']['local_execution']
            target = local
            for key in path[:-1]:
                target = target[key]
            target[path[-1]] = value
            self.rebind_returned_fixture(q)
            with self.subTest(field=path), self.assertRaises(ValueError):
                self.verify(q)
        for field in ('execution_identity', 'split_execution'):
            self.rebind_returned_fixture(self.q)
            q = copy.deepcopy(self.q)
            q['split_host_execution']['consumer_receipt'][field] = {}
            with self.subTest(returned_field=field), self.assertRaises(ValueError):
                self.verify(q)

    def test_returned_original_execution_and_descriptor_bytes_cannot_drift(self):
        for name in ('execution.json', 'split-execution.json'):
            self.rebind_returned_fixture(self.q)
            path = self.returned / 'proof' / name
            path.write_bytes(path.read_bytes() + b' ')
            with self.subTest(proof=name), self.assertRaisesRegex(ValueError, 'Exact receipt bytes'):
                self.verify()

    def test_release_receipt_cannot_replace_original_debug(self):
        q = copy.deepcopy(self.q)
        q['split_host_execution']['contract']['configuration'] = 'Release-Anytype'
        with self.assertRaises(ValueError):
            self.verify(q)


if __name__ == '__main__':
    unittest.main()
