"""Exact retained consumer transport faults; no native acceptance credit."""
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
import zipfile

from application_framework_products import inventory
from application_split_admission import materialize_consumer_for_ownership


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class InspectionControls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve()
        self.work, self.evidence, self.retention = [self.base / x for x in ('work', 'evidence', 'retained')]
        for directory in (self.work, self.evidence, self.retention):
            directory.mkdir()
        self.app = self.base / 'OriginalEditorConsumer.app'
        self.app.mkdir(mode=0o750)
        (self.app / 'Frameworks').mkdir(mode=0o755)
        (self.app / 'Consumer').write_bytes(b'fixture real file\0payload')
        (self.app / 'Consumer').chmod(0o751)
        (self.app / 'Frameworks/Dependency').write_bytes(b'fixture exact dependency bytes')
        self.expected = inventory(self.app)
        self.record = {'archive_name': 'consumer-app.zip', 'file_modes': {}, 'directories': {}}
        with zipfile.ZipFile(self.retention / 'consumer-app.zip', 'x') as archive:
            for path in [self.app, *sorted(self.app.rglob('*'))]:
                relative = path.relative_to(self.app).as_posix()
                self.record['directories' if path.is_dir() else 'file_modes'][relative] = stat.S_IMODE(path.stat().st_mode)
                archive.write(path, self.app.name + ('/' + relative if relative != '.' else ''))
        (self.retention / 'consumer-app-inventory.json').write_text(json.dumps(self.expected))
        self.record.update(archive_sha256=sha(self.retention / 'consumer-app.zip'),
                           consumer_inventory_sha256=sha(self.retention / 'consumer-app-inventory.json'))
        self.contract = {'compiler': {'work': str(self.work), 'host': {'hostname': 'compiler-fixture'}},
                         'consumer': {'work': '/fixture/remote-consumer', 'host': {'hostname': 'consumer-fixture'}}}

    def tearDown(self):
        self.tmp.cleanup()

    def restore(self):
        return materialize_consumer_for_ownership(self.retention, self.record,
            self.work, self.evidence, self.contract)

    def test_exact_signed_bytes_and_modes_without_transferring_owner(self):
        result = self.restore()
        path = Path(result['path'])
        self.assertEqual(inventory(path), self.expected)
        self.assertEqual(stat.S_IMODE((path / 'Consumer').stat().st_mode), 0o751)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o750)
        self.assertEqual(result['actual_consumer_owner'], self.contract['consumer'])
        self.assertFalse(result['compiled_on_inspection_host'])
        self.assertFalse(result['runtime_identity_transferred'])
        self.assertFalse(result['sdk_qualification_granted'])

    def test_same_machine_preserves_independent_consumer_ownership(self):
        from application_split_admission import machine_identity
        for owner in self.contract.values():
            owner['host'] = machine_identity()
        result = self.restore()
        self.assertTrue(result['compiled_on_inspection_host'])
        self.assertTrue(result['runtime_on_inspection_host'])
        self.assertNotEqual(result['actual_compiler_owner'], result['actual_consumer_owner'])
        self.assertFalse(result['runtime_identity_transferred'])
        self.assertFalse(result['sdk_qualification_granted'])

    def test_changed_archive_is_rejected(self):
        with (self.retention / 'consumer-app.zip').open('ab') as stream:
            stream.write(b'altered')
        with self.assertRaisesRegex(ValueError, 'changed before local inspection'):
            self.restore()
        self.assertFalse((self.work / 'consumer-derived').exists())

    def test_aliased_destination_is_rejected(self):
        (self.work / 'consumer-derived').symlink_to(self.base / 'outside', target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.restore()
        self.assertFalse((self.base / 'outside').exists())

    def test_existing_inspection_copy_is_preserved(self):
        first = self.restore()
        with self.assertRaisesRegex(ValueError, 'already exists'):
            self.restore()
        self.assertEqual(inventory(Path(first['path'])), self.expected)

    def test_traversal_inventory_is_rejected(self):
        altered = {'../escape': next(iter(self.expected.values()))}
        (self.retention / 'consumer-app-inventory.json').write_text(json.dumps(altered))
        self.record['consumer_inventory_sha256'] = sha(self.retention / 'consumer-app-inventory.json')
        self.record['file_modes'] = {'../escape': 0o644}
        with self.assertRaises(ValueError):
            self.restore()
        self.assertFalse((self.base / 'escape').exists())


if __name__ == '__main__':
    unittest.main()
