"""Metadata and inverse controls only; no SDK cache staging or acceptance."""
import copy
import json
from pathlib import Path
import unittest

import generate_split_release_package_cache as binding


class SplitReleaseCacheBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        here = Path(__file__).resolve().parent
        cls.originals = {name: (here / name).read_bytes() for name in binding.NAMES}

    def fixture(self):
        original = json.loads(self.originals[binding.POLICY])
        root = Path('/fixture/new-original-source')
        work, evidence = root / 'build/compiler-work', root / 'build/compiler-evidence'
        owner = 'local-11111111-2222-4333-8444-555555555555'
        local = {'source_sha': '1' * 40, 'execution_id': owner, 'root': str(root),
                 'work_root': str(work), 'evidence_root': str(evidence),
                 'head_branch': 'otz/original-editor-app-successor-475cf768',
                 'host': {'system': 'Darwin', 'architecture': 'arm64'}}
        identity = {'producer_kind': 'local-mac', 'run_id': owner,
                    'source_sha': '1' * 40, 'local_execution': local}
        before = {'head_sha': '1' * 40, 'run_id': owner, 'execution_identity': identity,
                  'assistant_dependency_source': {'hanlin_source': '2' * 40,
                                                  'application_sdk': {'mode': 'application-v1'}}}
        execution = {'source_sha': '1' * 40, 'run_id': owner, 'control_sha': '3' * 40,
                     'execution_identity': copy.deepcopy(identity)}
        old_root = Path(original['source_root'])
        old_work = old_root / Path(original['seed_relative_path']).parent
        state = binding.relocated(original['workspace_state'], old_root, old_work, root, work)
        lock = {'pins': list(copy.deepcopy(original['pins']).values())}
        return original, before, execution, lock, state, root

    def bind(self, values):
        original, before, execution, lock, state, root = values
        return binding.bind_metadata(original, before, execution, lock, state, root,
                                     binding.encoded(before), binding.encoded(state))

    def test_preview_keeps_actual_source_and_requires_future_qualification(self):
        values = self.fixture()
        policy = self.bind(values)
        self.assertEqual(policy['source_sha'], values[1]['head_sha'])
        self.assertEqual(policy['debug_owner'], values[1]['run_id'])
        self.assertIsNone(policy['qualification']['sha256'])
        self.assertTrue(policy['cache_only'])
        self.assertFalse(policy['new_native_acceptance'])
        self.assertEqual(len(policy['pins']), 79)
        self.assertEqual(len(policy['workspace_state']['object']['artifacts']), 47)

    def test_both_original_algorithms_have_exact_byte_inverse(self):
        generated, manifest = binding.derive(self.originals, self.bind(self.fixture()))
        self.assertFalse(manifest['package_clone_performed'])
        for row in manifest['adapters']:
            raw = generated[row['derived']].decode()
            for old, new in reversed(row['edits']):
                self.assertEqual(raw.count(new), 1)
                raw = raw.replace(new, old, 1)
            self.assertEqual(raw.encode(), self.originals[row['original']])

    def test_wrong_source_owner_host_or_control_cannot_bind(self):
        changes = [('source', '0' * 40), ('owner', 'local-other'), ('host', 'Linux'), ('control', 'unknown')]
        for field, value in changes:
            with self.subTest(field=field):
                values = self.fixture()
                if field == 'source': values[1]['head_sha'] = value
                elif field == 'owner': values[2]['run_id'] = value
                elif field == 'host': values[1]['execution_identity']['local_execution']['host']['system'] = value
                else: values[2]['control_sha'] = value
                with self.assertRaisesRegex(ValueError, 'actual new compiler owner'):
                    self.bind(values)

    def test_historical_hanlin_or_mode_cannot_bind(self):
        for key, value in [('hanlin_source', json.loads(self.originals[binding.POLICY])['hanlin_source']),
                           ('mode', 'unqualified')]:
            with self.subTest(key=key):
                values = self.fixture()
                if key == 'mode': values[1]['assistant_dependency_source']['application_sdk'][key] = value
                else: values[1]['assistant_dependency_source'][key] = value
                with self.assertRaisesRegex(ValueError, 'Hanlin source'):
                    self.bind(values)

    def test_pin_revision_or_missing_pin_rejected(self):
        for change in ('revision', 'omission'):
            with self.subTest(change=change):
                values = self.fixture()
                if change == 'revision': values[3]['pins'][0]['state']['revision'] = '0' * 40
                else: values[3]['pins'].pop()
                with self.assertRaisesRegex(ValueError, '79 dependency pins'):
                    self.bind(values)

    def test_artifact_or_checkout_changes_rejected(self):
        for change in ('remote-checksum', 'local-path', 'checkout-path', 'prebuilt'):
            with self.subTest(change=change):
                values = self.fixture()
                obj = values[4]['object']
                if change == 'remote-checksum':
                    next(row for row in obj['artifacts'] if row['source']['type'] == 'remote')['source']['checksum'] = '0' * 64
                elif change == 'local-path':
                    next(row for row in obj['artifacts'] if row['source']['type'] == 'local')['path'] = '/different/owner/input.xcframework'
                elif change == 'checkout-path': obj['dependencies'][0]['subpath'] = '../different-owner'
                else: obj['prebuilts'].append({'unreviewed': True})
                with self.assertRaisesRegex(ValueError, 'beyond owner paths'):
                    self.bind(values)

    def test_artifact_order_is_preserved_and_duplicates_rejected(self):
        values = self.fixture()
        values[4]['object']['artifacts'].reverse()
        policy = self.bind(values)
        self.assertEqual(policy['workspace_state'], values[4])
        values[4]['object']['artifacts'][0] = copy.deepcopy(values[4]['object']['artifacts'][1])
        with self.assertRaisesRegex(ValueError, 'missing or repeated'):
            self.bind(values)

    def test_relocation_does_not_change_similar_prefixes(self):
        old_root = Path('/original/root')
        old_work = old_root / 'build/work'
        value = ['/original/rooted/elsewhere', '/original/root/build/work-other/file',
                 '/original/root/build/work/SourcePackages/file', 'https://example.invalid/original/root']
        self.assertEqual(binding.relocated(value, old_root, old_work, Path('/new/root'), Path('/new/work')),
                         ['/original/rooted/elsewhere', '/new/root/build/work-other/file',
                          '/new/work/SourcePackages/file', 'https://example.invalid/original/root'])

    def test_acceptance_boundary_and_original_authority_are_fixed(self):
        policy = self.bind(self.fixture())
        for field in ('cache_only', 'new_native_acceptance'):
            changed = copy.deepcopy(policy)
            changed[field] = not changed[field]
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'acceptance boundary'):
                binding.derive(self.originals, changed)


if __name__ == '__main__':
    unittest.main()
