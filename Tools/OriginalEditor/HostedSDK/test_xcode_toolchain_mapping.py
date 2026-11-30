#!/usr/bin/env python3
"""Component controls with real captured SDKSettings bytes; no native acceptance.

Temporary files and synthetic descriptors test the narrow read boundary. No
Apple command, GitHub service, toolchain installation or producer is executed.
"""
import base64
import copy
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from HostedSDK import xcode_toolchain_mapping as mapping

CAPTURE = Path(__file__).parent / 'xcode-path-review-20261130/sdksettings-observation.json'


class XcodeMappingControls(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='sdk-settings-component-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.bundle = self.root / 'physical-Xcode.app'
        self.evidence = self.root / 'evidence'
        self.capture = json.loads(CAPTURE.read_bytes())
        self.assertEqual(self.capture['status'], 'EXACT_PINNED_BYTES_READ_ONLY')
        self.raw = {}
        for row in self.capture['files']:
            logical = PurePosixPath(row['originalLogicalPath'])
            relative = str(logical.relative_to(mapping.LOGICAL_XCODE))
            pin = mapping.SETTINGS[relative]
            raw = base64.b64decode(row['base64'], validate=True)
            self.assertEqual((len(raw), hashlib.sha256(raw).hexdigest()),
                             (pin['bytes'], pin['sha256']))
            path = self.bundle / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            self.raw[str(logical)] = raw
        self.patch = mock.patch.object(mapping, 'PHYSICAL_XCODE', self.bundle)
        self.patch.start()
        self.addCleanup(self.patch.stop)
        self.reads = mapping.PhysicalReads({'component_only': True},
                                         {'component_only': True}, self.evidence)
        self.retention = {'source_sha': mapping.DONOR_SOURCE, 'index_sha256': mapping.DONOR_INDEX}

    def observe(self, key):
        raw = self.raw[key]
        path = self.reads.read_path(PurePosixPath(key), len(raw))
        with path.open('rb') as stream:
            actual = stream.read()
            self.assertEqual(actual, raw)
            self.reads.observe_stream(PurePosixPath(key), stream, len(actual),
                                      hashlib.sha256(actual).hexdigest())
        return {'original_path': key, 'member': 'files' + key, 'bytes': len(raw),
                'sha256': hashlib.sha256(raw).hexdigest()}

    def observed(self):
        return {row['member']: row for row in (self.observe(key) for key in self.raw)}

    def test_real_bytes_keep_original_index_and_separate_physical_provenance(self):
        observed = self.observed()
        original = json.dumps(observed, sort_keys=True)
        reference = self.reads.finish(self.retention, observed)
        raw = Path(reference['path']).read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(), reference['sha256'])
        value = json.loads(raw)
        self.assertEqual(original, json.dumps(observed, sort_keys=True))
        self.assertFalse(value['sdk_acceptance'])
        self.assertFalse(value['retained_index_modified'])
        self.assertEqual(value['external_files_written'], 0)
        self.assertEqual(len(value['files']), 2)
        for row in value['files']:
            self.assertEqual(row['member'], 'files' + row['original_path'])
            self.assertNotEqual(row['original_path'], row['physical_read_path'])
            self.assertEqual(Path(row['physical_read_path']).read_bytes(), self.raw[row['original_path']])

    def test_missing_second_read_cannot_finish(self):
        row = self.observe(next(iter(self.raw)))
        with self.assertRaisesRegex(RuntimeError, 'Both exact'):
            self.reads.finish(self.retention, {row['member']: row})

    def test_third_xcode_path_is_not_a_general_prefix_relocation(self):
        with self.assertRaisesRegex(RuntimeError, 'third Xcode'):
            self.reads.read_path(mapping.LOGICAL_XCODE / 'Contents/Developer/usr/bin/swiftc', 1)

    def test_other_toolchains_and_native_paths_are_literal(self):
        for key in ('/Users/runner/hostedtoolcache/go/1.26.5/arm64/bin/go',
                    '/Library/Frameworks/Python.framework/Versions/3.12/bin/python3.12',
                    '/owned/native/build/original-proof.json'):
            path = PurePosixPath(key)
            self.assertIs(self.reads.read_path(path, 1), path)

    def test_retained_size_cannot_change(self):
        key = next(iter(self.raw))
        with self.assertRaisesRegex(RuntimeError, 'size differs'):
            self.reads.read_path(PurePosixPath(key), len(self.raw[key]) + 1)

    def test_same_size_wrong_content_is_rejected(self):
        relative, pin = next(iter(mapping.SETTINGS.items()))
        path = self.bundle / relative
        raw = path.read_bytes()
        path.write_bytes(bytes([raw[0] ^ 1]) + raw[1:])
        with self.assertRaisesRegex(RuntimeError, 'pinned donor bytes'):
            mapping.pinned_file(path, pin)

    def test_missing_file_and_directory_cannot_supply_settings(self):
        relative, pin = next(iter(mapping.SETTINGS.items()))
        path = self.bundle / relative
        path.unlink()
        with self.assertRaises(FileNotFoundError):
            mapping.pinned_file(path, pin)
        path.mkdir()
        with self.assertRaisesRegex(RuntimeError, 'type or size'):
            mapping.pinned_file(path, pin)

    def test_leaf_alias_is_rejected(self):
        relative, pin = next(iter(mapping.SETTINGS.items()))
        path = self.bundle / relative
        original = path.with_suffix('.original')
        path.rename(original)
        path.symlink_to(original)
        with self.assertRaisesRegex(RuntimeError, 'aliased physical'):
            mapping.pinned_file(path, pin)

    def test_parent_alias_is_rejected(self):
        relative, pin = next(iter(mapping.SETTINGS.items()))
        alias = self.root / 'alias.app'
        alias.symlink_to(self.bundle, target_is_directory=True)
        with self.assertRaisesRegex(RuntimeError, 'aliased physical'):
            mapping.pinned_file(alias / relative, pin)

    def test_same_bytes_replaced_file_identity_is_rejected(self):
        key = next(iter(self.raw))
        path = Path(self.reads.files[key]['physical_path'])
        replacement = path.with_suffix('.replacement')
        replacement.write_bytes(path.read_bytes())
        os.replace(replacement, path)
        with self.assertRaisesRegex(RuntimeError, 'changed before'):
            self.reads.read_path(PurePosixPath(key), len(self.raw[key]))

    def test_foreign_descriptor_with_exact_bytes_is_rejected(self):
        key = next(iter(self.raw))
        other = self.root / 'foreign.plist'
        other.write_bytes(self.raw[key])
        with other.open('rb') as stream, self.assertRaisesRegex(RuntimeError, 'open or named'):
            self.reads.observe_stream(PurePosixPath(key), stream, len(self.raw[key]),
                                      hashlib.sha256(self.raw[key]).hexdigest())

    def test_changed_stream_digest_and_duplicate_observation_are_rejected(self):
        key = next(iter(self.raw))
        path = Path(self.reads.files[key]['physical_path'])
        with path.open('rb') as stream, self.assertRaisesRegex(RuntimeError, 'differs or was observed twice'):
            self.reads.observe_stream(PurePosixPath(key), stream, len(self.raw[key]), '0' * 64)
        self.observe(key)
        with self.assertRaisesRegex(RuntimeError, 'observed twice'):
            self.observe(key)

    def test_changed_file_after_stream_is_rejected_at_finish(self):
        observed = self.observed()
        key = next(iter(self.raw))
        path = Path(self.reads.files[key]['physical_path'])
        path.write_bytes(b'X' + self.raw[key][1:])
        with self.assertRaisesRegex(RuntimeError, 'changed before closure'):
            self.reads.finish(self.retention, observed)

    def test_original_path_or_hash_cannot_be_relabelled(self):
        observed = self.observed()
        for field in ('original_path', 'member', 'sha256'):
            changed = copy.deepcopy(observed)
            changed[next(iter(changed))][field] = 'changed'
            with self.subTest(field=field), self.assertRaisesRegex(RuntimeError, 'member path or hash'):
                self.reads.finish(self.retention, changed)

    def test_other_donor_source_and_index_are_rejected(self):
        observed = self.observed()
        for field in ('source_sha', 'index_sha256'):
            changed = {**self.retention, field: '0' * len(self.retention[field])}
            with self.subTest(field=field), self.assertRaisesRegex(RuntimeError, 'another native donor'):
                self.reads.finish(changed, observed)

    def test_default_route_is_noop_without_files_commands_or_descriptor(self):
        with mock.patch.dict(os.environ, {mapping.runner_route.SELECTION_VARIABLE: ''}), \
             mock.patch.object(mapping.subprocess, 'run', side_effect=AssertionError('Unexpected command')), \
             mock.patch.object(mapping.runner_route, 'validate_environment', side_effect=AssertionError('Unexpected descriptor')):
            self.assertIsNone(mapping.for_current_route(self.root / 'missing', {}, self.root / 'absent'))
        self.assertFalse((self.root / 'absent').exists())

    def test_unknown_or_unadmitted_route_cannot_map(self):
        with mock.patch.dict(os.environ, {mapping.runner_route.SELECTION_VARIABLE: 'foreign'}), \
             self.assertRaisesRegex(RuntimeError, 'Unknown original SDK'):
            mapping.for_current_route(self.root, self.retention, self.evidence)
        with mock.patch.dict(os.environ, {mapping.runner_route.SELECTION_VARIABLE: mapping.runner_route.ROUTE,
                                         'RUNNER_ENVIRONMENT': 'github-hosted'}), \
             self.assertRaisesRegex(RuntimeError, 'actual Apple runner'):
            mapping.for_current_route(self.root, self.retention, self.evidence)

    def test_failed_actual_signature_command_cannot_create_read_mapping(self):
        developer = str(self.bundle / 'Contents/Developer')
        with mock.patch.dict(os.environ, {mapping.runner_route.SELECTION_VARIABLE: mapping.runner_route.ROUTE,
                                         'DEVELOPER_DIR': developer}), \
             mock.patch.object(mapping.runner_route, 'validate_environment', return_value={'component_only': True}), \
             mock.patch.object(mapping.platform, 'system', return_value='Darwin'), \
             mock.patch.object(mapping.platform, 'machine', return_value='arm64'), \
             mock.patch.object(mapping, 'DEVELOPER_DIR', developer), \
             mock.patch.object(mapping, 'BUNDLE_METADATA', {}), \
             mock.patch.object(mapping.subprocess, 'run',
                 return_value=subprocess.CompletedProcess(['component-only'], 1, b'', b'synthetic signature failure')) as command, \
             self.assertRaisesRegex(RuntimeError, 'verification command failed'):
            mapping.for_current_route(self.root, self.retention, self.evidence)
        self.assertEqual(command.call_count, 1)
        value = json.loads((self.evidence / 'NATIVE_TOOLCHAIN_CHECKS.json').read_bytes())
        self.assertEqual(value['status'], 'FAIL')
        self.assertEqual(value['commands'][0]['argv'][0], '/usr/bin/codesign')
        self.assertEqual(value['commands'][0]['argv'][5], '=anchor apple and identifier = "com.apple.dt.Xcode"')
        self.assertEqual(value['commands'][0]['returncode'], 1)
        self.assertFalse((self.evidence / 'NATIVE_TOOLCHAIN_PHYSICAL_READS.json').exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
