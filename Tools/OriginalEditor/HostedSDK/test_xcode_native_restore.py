#!/usr/bin/env python3
"""POSIX transport integration controls, not real native-donor qualification.

The tar/index and outer authentication are explicitly synthetic, while the two
SDKSettings payloads are the actual captured, hash-pinned Apple files. The real
restorer and all its original member/index predicates execute unchanged.
"""
import base64
import contextlib
import copy
import hashlib
import io
import json
from pathlib import Path, PurePosixPath
import sys
import tarfile
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import hosted_private_transport as transport
from HostedSDK import xcode_toolchain_mapping as mapping

CAPTURE = Path(__file__).parent / 'xcode-path-review-20261130/sdksettings-observation.json'


class NativeRestoreMappingControls(unittest.TestCase):
    def exercise(self, kind):
        with tempfile.TemporaryDirectory(prefix='sdk-read-mapping-transport-') as temp:
            root = Path(temp).resolve()
            native, bundle = root / 'native', root / 'existing-Xcode.app'
            sdk, evidence = native / 'candidate', root / 'evidence'
            sdk.mkdir(parents=True)
            capture = json.loads(CAPTURE.read_bytes())
            values, original_bytes = [], {}
            for row in capture['files']:
                logical = Path(row['originalLogicalPath'])
                relative = PurePosixPath(str(logical)).relative_to(mapping.LOGICAL_XCODE)
                raw = base64.b64decode(row['base64'], validate=True)
                self.assertEqual(hashlib.sha256(raw).hexdigest(), row['sha256'])
                path = bundle / str(relative)
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                original_bytes[path] = raw
                values.append((logical, raw))
            local = native / 'build/component-fixture.bin'
            values.append((local, b'SYNTHETIC_TRANSPORT_COMPONENT_NOT_NATIVE_ACCEPTANCE\x00\xff'))
            if kind == 'wrong_archive_bytes':
                path, raw = values[0]
                values[0] = (path, bytes([raw[0] ^ 1]) + raw[1:])
            if kind == 'missing_second':
                values.pop(1)
            if kind == 'third_xcode_path':
                values.append((Path(str(mapping.LOGICAL_XCODE / 'Contents/Developer/usr/bin/swiftc')), b'foreign'))
            rows = [{'original_path': str(path), 'member': 'files' + str(path),
                     'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
                    for path, raw in values]
            if kind == 'index_relabel':
                rows[0]['original_path'] = str(bundle / 'rewritten-historical-path')
            index = {'schema': 'otzaria.actual-hosted-file-transport/1',
                     'producer_source_sha': 'a' * 40, 'files': sorted(rows, key=lambda row: row['original_path']),
                     'scope': 'SYNTHETIC_COMPONENT_TRANSPORT_ONLY', 'acceptance_inferred': False}
            encoded = (json.dumps(index, indent=2, sort_keys=True) + '\n').encode()
            index_hash = hashlib.sha256(encoded).hexdigest()
            output = io.BytesIO()
            with tarfile.open(fileobj=output, mode='w:gz') as archive:
                for path, raw in values + ([values[0]] if kind == 'duplicate' else []):
                    member = tarfile.TarInfo('files' + str(path))
                    member.size, member.mode = len(raw), 0o644
                    archive.addfile(member, io.BytesIO(raw))
                member = tarfile.TarInfo('CLOSURE-FILE_INDEX.json')
                member.size = len(encoded)
                archive.addfile(member, io.BytesIO(encoded))

            class FixtureInput(io.BytesIO):
                def __init__(self, expected):
                    super().__init__(output.getvalue())
                    self.completed = expected
                def drain(self):
                    self.read()

            retention = {'scope': 'ACTUAL_ORIGINAL_NATIVE_COMPLETE_CLOSURE', 'qualification_status': 'PASS',
                         'source_sha': 'a' * 40, 'parts': [], 'index_sha256': index_hash,
                         'file_count': len(values), 'uncompressed_bytes': sum(len(raw) for _, raw in values)}
            reasons = {
                'wrong_archive_bytes': 'Existing source/toolchain bytes differ',
                'missing_second': 'Both exact SDKSettings',
                'third_xcode_path': 'Unreviewed third Xcode',
                'duplicate': 'nonregular or duplicate',
                'index_relabel': 'differs from the actual immutable transport index',
            }
            with mock.patch.object(mapping, 'PHYSICAL_XCODE', bundle), \
                 mock.patch.object(mapping, 'DONOR_SOURCE', 'a' * 40), \
                 mock.patch.object(mapping, 'DONOR_INDEX', index_hash), \
                 mock.patch.object(transport, 'InputParts', FixtureInput), \
                 mock.patch.object(transport, 'private_release', return_value={'draft': True}):
                reads = mapping.PhysicalReads({'component_only': True}, {'component_only': True}, evidence)
                expected_error = self.assertRaisesRegex(RuntimeError, reasons[kind]) if kind != 'exact' else contextlib.nullcontext()
                with expected_error:
                    result = transport.restore_native(retention, native, sdk, evidence, physical_reads=reads)
                if kind == 'exact':
                    self.assertEqual(result['status'], 'EXACT_PRIVATE_NATIVE_CLOSURE_RESTORED')
                    self.assertEqual(local.read_bytes(), values[-1][1])
                    self.assertEqual((evidence / 'NATIVE_RETAINED_FILE_INDEX.json').read_bytes(), encoded)
                    proof = json.loads(Path(result['installed_toolchain_physical_reads']['path']).read_bytes())
                    self.assertEqual(len(proof['files']), 2)
                    self.assertFalse(proof['sdk_acceptance'])
                    self.assertEqual({row['original_path'] for row in proof['files']},
                                     {str(path) for path, _ in values[:2]})
                else:
                    self.assertFalse((evidence / 'NATIVE_TOOLCHAIN_PHYSICAL_READS.json').exists())
            for path, raw in original_bytes.items():
                self.assertEqual(path.read_bytes(), raw)

    def test_complete_exact_transport_preserves_original_index_bytes(self):
        self.exercise('exact')
    def test_wrong_archive_settings_bytes_are_rejected(self):
        self.exercise('wrong_archive_bytes')
    def test_missing_second_original_member_is_rejected(self):
        self.exercise('missing_second')
    def test_third_xcode_member_is_rejected(self):
        self.exercise('third_xcode_path')
    def test_duplicate_original_member_is_rejected(self):
        self.exercise('duplicate')
    def test_relabelled_original_index_is_rejected(self):
        self.exercise('index_relabel')


if __name__ == '__main__':
    if sys.platform == 'win32':
        raise SystemExit('These unchanged POSIX absolute-path transport controls require a POSIX host.')
    unittest.main(verbosity=2)
