"""Portable real-tar/path boundary controls; no Mac/runner/native acceptance."""
import contextlib
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import tarfile
import tempfile
import unittest
from unittest.mock import patch

SOURCE = Path(__file__).with_name('prepare_payloads.py')
spec = importlib.util.spec_from_file_location('runner_payload', SOURCE)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


def archive(path, additions=()):
    with tarfile.open(path, 'w:gz') as out:
        for name in ('.', 'bin', 'externals', 'externals/node', 'externals/node/bin'):
            item = tarfile.TarInfo(name)
            item.type, item.mode = tarfile.DIRTYPE, 0o755
            out.addfile(item)
        for name, content, mode in [('run.sh', b'PUBLIC OFFICIAL SCRIPT FIXTURE\n', 0o755),
                                    ('externals/node/bin/node', b'NOT EXECUTED\n', 0o744)]:
            item = tarfile.TarInfo(name)
            item.mode, item.size = mode, len(content)
            out.addfile(item, io.BytesIO(content))
        item = tarfile.TarInfo('bin/node')
        item.type, item.mode, item.linkname = tarfile.SYMTYPE, 0o777, '../externals/node/bin/node'
        out.addfile(item)
        for item, raw in additions:
            out.addfile(item, io.BytesIO(raw) if raw is not None else None)


class PayloadBoundaries(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='runner-payload-control-')
        self.base = Path(self.tmp.name)
        self.archive = self.base / 'official.tar.gz'
        self.root, self.proof = self.base / 'roles', self.base / 'proof'
        archive(self.archive)
        with self.archive.open('rb') as source:
            self.expected = m.archive_manifest(source)
        self.plan = {'maximumSeconds': 60, 'settlementReserveSeconds': 25,
                     'tarSecondsPerRole': 10, 'monitorIntervalSeconds': .01,
                     'sourcePackage': {'sha256': hashlib.sha256(self.archive.read_bytes()).hexdigest(),
                                       'identity': m.identity(self.archive.lstat())},
                     'budget': {'osFloor': 2 * 1024**2, 'proofCap': 1024**2,
                                'completePayloadChargeAllowancePerCopy': 512 * 1024,
                                'threeRolePayloadAllowance': 3 * 512 * 1024,
                                'initialAdmissionBytes': 5 * 1024**2},
                     'guards': {'proofReserveBytes': 4096}}
        self.scope = patch.multiple(m, ARCHIVE=self.archive, ROOT=self.root, EVIDENCE=self.proof,
                                    maintenance_locks=contextlib.nullcontext, owners_clear=lambda: None,
                                    free_bytes=lambda: 100 * 1024**2)
        self.scope.start()

    def tearDown(self):
        self.scope.stop()
        self.tmp.cleanup()

    def test_real_three_role_extraction_preserves_file_modes_and_links_without_configuration(self):
        result = m.Preparation(self.plan, None).execute(self.expected)
        self.assertEqual(result['state'], 'PREPARED_THREE_AUTHENTIC_UNCONFIGURED_PAYLOADS')
        self.assertEqual(len(result['roles']), 3)
        self.assertEqual(result['runnerRegistrations'], 0)
        self.assertEqual(result['listenersStarted'], 0)
        self.assertEqual(result['configurationScriptsInvoked'], 0)
        for role in m.ROLES:
            actual, ids = m.payload_manifest(self.root / role)
            self.assertEqual(actual, self.expected)
            self.assertFalse((self.root / role / '.runner').exists())
            self.assertEqual((self.root / role / 'externals/node/bin/node').stat().st_mode & 0o777, 0o744)

    def test_configuration_member_is_rejected_before_any_destination_exists(self):
        item = tarfile.TarInfo('.credentials')
        item.size, item.mode = 4, 0o600
        archive(self.archive, [(item, b'FAKE')])
        with self.archive.open('rb') as source, self.assertRaisesRegex(RuntimeError, 'configuration'):
            m.archive_manifest(source)
        self.assertFalse(self.root.exists())

    def test_escaping_symlink_is_rejected_before_extraction(self):
        item = tarfile.TarInfo('bin/escape')
        item.type, item.linkname, item.mode = tarfile.SYMTYPE, '../../foreign', 0o777
        archive(self.archive, [(item, None)])
        with self.archive.open('rb') as source, self.assertRaisesRegex(RuntimeError, 'escapes'):
            m.archive_manifest(source)
        self.assertFalse(self.root.exists())

    def test_duplicate_archive_destination_is_rejected(self):
        item = tarfile.TarInfo('run.sh')
        item.size, item.mode = 5, 0o755
        archive(self.archive, [(item, b'OTHER')])
        with self.archive.open('rb') as source, self.assertRaisesRegex(RuntimeError, 'Duplicate'):
            m.archive_manifest(source)

    def test_capacity_refusal_precedes_all_owned_destination_writes(self):
        with patch.object(m, 'free_bytes', lambda: 4 * 1024**2), self.assertRaisesRegex(RuntimeError, 'budget'):
            m.Preparation(self.plan, None).execute(self.expected)
        self.assertFalse(self.root.exists())
        self.assertFalse(self.proof.exists())

    def test_foreign_existing_destination_is_preserved(self):
        self.root.mkdir()
        witness = self.root / 'foreign.txt'
        witness.write_bytes(b'owned by somebody else\n')
        before = m.identity(witness.lstat())
        with self.assertRaisesRegex(RuntimeError, 'Fresh'):
            m.Preparation(self.plan, None).execute(self.expected)
        self.assertEqual(m.identity(witness.lstat()), before)
        self.assertEqual(witness.read_bytes(), b'owned by somebody else\n')
        self.assertFalse(self.proof.exists())

    def test_actual_role_corruption_retains_partial_and_failure_receipt(self):
        class Corrupted(m.Preparation):
            def extract(inner, role):
                result = super(Corrupted, inner).extract(role)
                (result[0] / 'run.sh').write_bytes(b'ACTUAL FOREIGN MODIFICATION\n')
                return result
        with self.assertRaisesRegex(RuntimeError, 'differ'):
            Corrupted(self.plan, None).execute(self.expected)
        result = json.loads((self.proof / 'RESULT.json').read_text())
        self.assertEqual(result['state'], 'FAILED_PARTIAL_PAYLOADS_RETAINED')
        self.assertEqual(result['roles'], [])
        self.assertEqual((self.root / 'debug/run.sh').read_bytes(), b'ACTUAL FOREIGN MODIFICATION\n')
        self.assertFalse((self.root / 'iphoneos').exists())

    def test_source_identity_change_refuses_before_any_destination_write(self):
        self.archive.write_bytes(self.archive.read_bytes() + b'changed')
        with self.assertRaisesRegex(RuntimeError, 'identity'):
            m.Preparation(self.plan, None).execute(self.expected)
        self.assertFalse(self.root.exists())
        self.assertFalse(self.proof.exists())


if __name__ == '__main__':
    unittest.main(verbosity=2)
