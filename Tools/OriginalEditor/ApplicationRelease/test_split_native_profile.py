"""Focused new-source binding faults; fixtures never grant native acceptance."""
import ast
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest

import generate_split_native_profile as native


class NativeBindingControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = Path(os.environ.get('OTZARIA_NATIVE_PROFILE_ORIGINALS', str(Path(__file__).parent)))
        cls.originals = {name: (directory / name).read_bytes() for name in native.NAMES}

    def fixture(self):
        root = Path('/fixture/original-source')
        record = json.loads(self.originals['application-native-simulator-source-fresh05.json'])
        record.update(source_sha='1' * 40, revision='2' * 40, catalog_sha256='3' * 64)
        record['catalog_release_tag'] = record['python_artifact']['url'].rsplit('/', 2)[1]
        record.update(sdk_tree='4' * 40, application_source_state_sha256='5' * 64,
                      complete_physical_inventory_entries=27532)
        record['compiled_source_observation']['path'] = str(root / 'build/fresh-evidence/source-before.json')
        local = {'source_sha': record['source_sha'], 'head_branch': native.BRANCH, 'root': str(root),
                 'evidence_root': str(root / 'build/fresh-evidence'),
                 'execution_id': 'local-11111111-2222-4333-8444-555555555555',
                 'host': {'system': 'Darwin', 'architecture': 'arm64'}}
        before = {'head_sha': record['source_sha'], 'run_id': local['execution_id'],
                  'execution_identity': {'producer_kind': 'local-mac', 'run_id': local['execution_id'],
                                         'local_execution': local},
                  'assistant_dependency_source': {'hanlin_source': record['revision'],
                    'application_source_adoption': {'source_manifest_sha256': record['application_source_state_sha256']},
                    'application_sdk': {'mode': 'application-v1',
                        'completePhysicalInventoryEntries': record['complete_physical_inventory_entries'],
                        'sourceContractSHA256': record['source_contract_sha256']}}}
        additional = json.loads(self.originals['application-additional-native-signing.json'])
        additional['source_revision'] = record['source_sha']
        additional['profiles']['TNSWidgets.framework']['original_source']['catalog_sha256'] = record['catalog_sha256']
        return root, record, before, additional

    def test_distinct_actual_source_binding(self):
        root, record, before, additional = self.fixture()
        native.validate_binding(record, before, root)
        files, manifest = native.derive(self.originals, record, additional)
        self.assertEqual(len(files), 19)
        self.assertFalse(manifest['framework_acceptance'])

    def test_identical_native_payload_republication_retains_original_predicates(self):
        _, record, _, additional = self.fixture()
        tag = 'sdk-native-v1-' + 'a' * 64
        record['catalog_release_tag'] = tag
        for row in (record['python_artifact'],
                    additional['profiles']['TNSWidgets.framework']['original_source']['artifact']):
            prefix, _, archive = row['url'].rsplit('/', 2)
            row['url'] = prefix + '/' + tag + '/' + archive
        generated, manifest = native.derive(self.originals, record, additional)
        self.assertEqual(len(generated), 19)
        self.assertFalse(manifest['framework_acceptance'])
        for row in manifest['adapters']:
            raw = generated[row['derived']].decode()
            for old, new in reversed(row['edits']):
                self.assertEqual(raw.count(new), 1)
                raw = raw.replace(new, old, 1)
            self.assertEqual(raw.encode(), self.originals[row['original']])

    def test_republication_rejects_changed_archive_or_native_binary(self):
        _, record, _, _ = self.fixture()
        original = record['python_artifact']
        for change in ('checksum', 'bytes', 'binary', 'extra'):
            current = copy.deepcopy(original)
            if change == 'checksum':
                current['checksum'] = '0' * 64
            elif change == 'bytes':
                current['bytes'] += 1
            elif change == 'binary':
                current['libraries'][0]['binarySHA256'] = '0' * 64
            else:
                current['additionalNativeArtifact'] = True
            with self.subTest(change=change), self.assertRaisesRegex(ValueError, 'payload identity'):
                native.republished_artifact(original, current, record['catalog_release_tag'])

    def test_republication_rejects_unbound_repository_tag_or_archive(self):
        _, record, _, _ = self.fixture()
        original = record['python_artifact']
        for url, tag in (
            (original['url'].replace('github.com', 'example.invalid'), record['catalog_release_tag']),
            (original['url'] + '?replacement=true', record['catalog_release_tag']),
            (original['url'], 'sdk-native-v1-' + 'f' * 64),
            (original['url'], 'unbound'),
        ):
            current = copy.deepcopy(original)
            current['url'] = url
            with self.subTest(url=url, tag=tag), self.assertRaises(ValueError):
                native.republished_artifact(original, current, tag)

    def test_wrong_source_rejected(self):
        root, record, before, _ = self.fixture()
        record['source_sha'] = '4' * 40
        with self.assertRaisesRegex(ValueError, 'actual new original'):
            native.validate_binding(record, before, root)

    def test_historical_source_cannot_be_relabelled(self):
        root, record, before, _ = self.fixture()
        record['source_sha'] = before['head_sha'] = native.OLD_SOURCE
        before['execution_identity']['local_execution']['source_sha'] = native.OLD_SOURCE
        with self.assertRaisesRegex(ValueError, 'actual new original'):
            native.validate_binding(record, before, root)

    def test_wrong_hanlin_source_rejected(self):
        root, record, before, _ = self.fixture()
        record['revision'] = '4' * 40
        with self.assertRaisesRegex(ValueError, 'Hanlin source contract'):
            native.validate_binding(record, before, root)

    def test_different_source_state_or_complete_inventory_rejected(self):
        root, record, before, _ = self.fixture()
        for field, replacement in [('application_source_state_sha256', '6' * 64),
                                   ('complete_physical_inventory_entries', 1)]:
            with self.subTest(field=field):
                changed = copy.deepcopy(record)
                changed[field] = replacement
                with self.assertRaisesRegex(ValueError, 'actual complete source observation'):
                    native.validate_binding(changed, before, root)

    def test_wrong_producer_host_rejected(self):
        root, record, before, _ = self.fixture()
        before['execution_identity']['local_execution']['host']['system'] = 'Linux'
        with self.assertRaisesRegex(ValueError, 'actual new original'):
            native.validate_binding(record, before, root)

    def test_original_observation_cannot_borrow_other_execution(self):
        root, record, before, _ = self.fixture()
        record['compiled_source_observation']['path'] = str(root / 'build/other/source-before.json')
        with self.assertRaisesRegex(ValueError, 'different compiler observation'):
            native.validate_binding(record, before, root)

    def test_unproved_native_acceptance_rejected(self):
        root, record, before, _ = self.fixture()
        record['framework_acceptance'] = True
        with self.assertRaisesRegex(ValueError, 'different compiler observation'):
            native.validate_binding(record, before, root)

    def test_tnswidgets_bytes_and_modes_cannot_change(self):
        _, record, _, additional = self.fixture()
        for field, replacement in [('sha256', '0' * 64), ('mode', 0o777)]:
            with self.subTest(field=field):
                mutated = copy.deepcopy(additional)
                row = next(iter(mutated['profiles']['TNSWidgets.framework']['files'].values()))
                row[field] = replacement
                with self.assertRaisesRegex(ValueError, 'original bytes, artifacts, modes'):
                    native.derive(self.originals, record, mutated)

    def test_llama_original_package_identity_cannot_change(self):
        _, record, _, additional = self.fixture()
        additional['profiles']['llama.framework']['original_source']['revision'] = '4' * 40
        with self.assertRaisesRegex(ValueError, 'original bytes, artifacts, modes'):
            native.derive(self.originals, record, additional)

    def test_original_preparer_and_scope_cannot_change(self):
        _, record, _, additional = self.fixture()
        for altered in ('bytes', 'scope'):
            with self.subTest(altered=altered):
                mutated = copy.deepcopy(record)
                if altered == 'bytes':
                    mutated['source_files']['Tools/Hanlin/prepare_application_sdk.py']['sha256'] = '4' * 64
                else:
                    mutated['source_files']['additional-allowed-input'] = {'bytes': 0, 'sha256': '4' * 64}
                with self.assertRaisesRegex(ValueError, 'scope or preparer changed'):
                    native.derive(self.originals, mutated, additional)

    def test_all_original_predicates_retained_exactly(self):
        _, record, _, additional = self.fixture()
        generated, manifest = native.derive(self.originals, record, additional)
        for row in manifest['adapters']:
            with self.subTest(helper=row['original']):
                adapted = generated[row['derived']].decode()
                for old, new in reversed(row['edits']):
                    self.assertEqual(adapted.count(new), 1)
                    adapted = adapted.replace(new, old, 1)
                self.assertEqual(adapted.encode(), self.originals[row['original']])

    def test_aliased_source_or_evidence_rejected_before_read(self):
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp).resolve()
            root, evidence, control = tmp / 'root', tmp / 'evidence', tmp / 'control'
            for path in (root, evidence, control):
                path.mkdir()
            for name, actual in [('root-alias', root), ('evidence-alias', evidence)]:
                alias = tmp / name
                alias.symlink_to(actual, target_is_directory=True)
                with self.subTest(alias=name), self.assertRaisesRegex(ValueError, 'Aliased native profile input'):
                    native.prepare(alias if actual == root else root,
                                   alias if actual == evidence else evidence,
                                   control, tmp / 'output')

    def test_original_bound_file_rejects_byte_substitution_and_alias(self):
        # Execute the exact original two small input predicates, with no stubs
        # for file reads, path resolution or hashing.
        namespace = {'Path': Path, 'require': native.require, 'digest': native.digest}
        for filename, function in [('application_native_simulator_signing.py', 'regular_file'),
                                   ('application_native_source_identity.py', 'bound_file')]:
            parsed = ast.parse(self.originals[filename])
            node = next(x for x in parsed.body if isinstance(x, ast.FunctionDef) and x.name == function)
            exec(compile(ast.Module(body=[node], type_ignores=[]), filename, 'exec'), namespace)
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp).resolve()
            member = root / 'input'
            member.write_bytes(b'original native input')
            expected = native.file_identity(member.read_bytes())
            self.assertEqual(namespace['bound_file'](member, root, expected), b'original native input')
            member.write_bytes(b'changed native input')
            with self.assertRaisesRegex(ValueError, 'source bytes differ'):
                namespace['bound_file'](member, root, expected)
            alias = root / 'alias'
            alias.symlink_to(member)
            with self.assertRaisesRegex(ValueError, 'Aliased native source input'):
                namespace['bound_file'](alias, root, native.file_identity(member.read_bytes()))


if __name__ == '__main__':
    unittest.main()
