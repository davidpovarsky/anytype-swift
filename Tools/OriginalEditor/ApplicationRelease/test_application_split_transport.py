"""Meaningful transport/provenance faults; these are not SDK acceptance tests."""
import copy
import hashlib
import json
import os
from pathlib import Path
import stat
import tempfile
import unittest
from unittest.mock import patch
import uuid
import zipfile

import application_split_transport as t


HOST = {'system': 'Darwin', 'architecture': 'arm64', 'hostname': 'fixture-mac'}


def contract(test):
    temp = tempfile.TemporaryDirectory()
    test.addCleanup(temp.cleanup)
    machine = patch.object(t, 'machine_identity', return_value=HOST.copy())
    machine.start()
    test.addCleanup(machine.stop)
    value = {'execution_mode': 'isolated-single-mac-v1', 'physical_host_independence': False,
        'schema': t.SCHEMA, 'repository': t.REPOSITORY,
        'acceptance': 'PROVENANCE_ONLY_NOT_ACCEPTANCE', 'configuration': 'Debug-Anytype', 'platform': 'iphonesimulator',
        'source': {'sha': 'a' * 40, 'tree': 'b' * 40, 'branch': 'otz/test-source'},
        'controller': {'sha': 'c' * 40, 'tree': 'd' * 40,
            'files': {'Tools/OriginalEditor/ApplicationRelease/guard.py': {'sha256': 'e' * 64, 'bytes': 123}}}}
    for role in ('compiler', 'consumer'):
        root = str(Path(temp.name).resolve() / role)
        (Path(root) / '.git').mkdir(parents=True)
        value[role] = {'execution_id': 'local-' + str(uuid.uuid4()),
            'host': HOST.copy(),
            'root': root, 'work': root + '/build/work', 'evidence': root + '/build/evidence'}
    return value


def pair(value):
    h = {'schema': t.SCHEMA, 'status': 'COMPILER_EXPORT_READY_RUNTIME_NOT_RUN',
        'contract_sha256': t.canonical(value), 'compiler': value['compiler'],
        'intended_consumer': value['consumer'], 'native_stageb_qualified': False}
    r = {'schema': t.SCHEMA, 'status': 'CONSUMER_RUNTIME_PASS_COMPILER_FINALIZATION_REQUIRED',
        'contract_sha256': t.canonical(value), 'compiler': value['compiler'], 'consumer': value['consumer'],
        'handoff_sha256': t.canonical(h), 'native_stageb_qualified': False,
        'external_consumer_build': 'PASS', 'signature_verified': True, 'cleanup_complete': True,
        'verified_runtime_observations': [{'language': s, 'status': 'ACTUAL_IMPORT_LINK_RESOURCE_RUNTIME_PASS'} for s in ['en', 'he']]}
    return h, r


class TransportTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.base = Path(self.tmp.name).resolve()
        self.root = self.base / 'input'
        self.root.mkdir(mode=0o700)
        (self.root / 'empty').mkdir(mode=0o750)
        (self.root / 'Frameworks').mkdir()
        (self.root / 'Frameworks' / 'binary').write_bytes(b'actual-file-bytes\0\xff')
        (self.root / 'Frameworks' / 'binary').chmod(0o751)
        (self.root / 'alias').symlink_to('Frameworks/binary')
        self.archive = self.base / 'archive.zip'

    def tearDown(self):
        self.tmp.cleanup()

    def packed(self):
        return t.pack(self.root, self.archive)

    def test_actual_file_mode_and_alias_roundtrip(self):
        receipt = self.packed()
        result = t.unpack(self.archive, receipt, self.base / 'restored')
        self.assertEqual(t.tree_inventory(self.root), t.tree_inventory(self.base / 'restored'))
        self.assertEqual(stat.S_IMODE((self.base / 'restored').stat().st_mode), 0o700)
        self.assertEqual(os.readlink(self.base / 'restored/alias'), 'Frameworks/binary')
        self.assertEqual(result['status'], 'EXACT_TRANSPORT_RESTORED_NOT_ACCEPTANCE')

    def test_archive_mutation_is_rejected(self):
        receipt = self.packed()
        with self.archive.open('ab') as stream:
            stream.write(b'mutated')
        with self.assertRaisesRegex(ValueError, 'archive or inventory'):
            t.unpack(self.archive, receipt, self.base / 'restored')
        self.assertFalse((self.base / 'restored').exists())

    def test_existing_destination_is_not_overwritten(self):
        receipt = self.packed()
        destination = self.base / 'restored'
        destination.mkdir()
        with self.assertRaisesRegex(ValueError, 'existing or aliased'):
            t.unpack(self.archive, receipt, destination)

    def test_external_symlink_is_rejected(self):
        (self.base / 'outside').write_text('outside')
        (self.root / 'escape').symlink_to('../outside')
        with self.assertRaisesRegex(ValueError, 'escapes'):
            t.tree_inventory(self.root)

    def test_absolute_alias_is_rejected(self):
        (self.root / 'absolute').symlink_to(self.root / 'Frameworks/binary')
        with self.assertRaisesRegex(ValueError, 'Absolute'):
            t.tree_inventory(self.root)

    def test_cyclic_alias_is_rejected(self):
        (self.root / 'cycle').symlink_to('cycle')
        with self.assertRaises((ValueError, RuntimeError, OSError)):
            t.tree_inventory(self.root)

    def test_inventory_escape_is_rejected(self):
        for name in ['../escape', '/absolute', 'a/../escape', 'a//b', 'a\\b']:
            with self.subTest(name=name), self.assertRaises(ValueError):
                t.validate_inventory({name: {'kind': 'directory', 'mode': 0o755}})

    def test_member_below_alias_is_rejected(self):
        rows = t.tree_inventory(self.root)
        rows['alias/child'] = {'kind': 'file', 'mode': 0o644, 'bytes': 0, 'sha256': hashlib.sha256(b'').hexdigest()}
        with self.assertRaisesRegex(ValueError, 'nested below an alias'):
            t.validate_inventory(rows)

    def test_case_collision_is_rejected(self):
        rows = t.tree_inventory(self.root)
        rows['ALIAS'] = dict(rows['alias'])
        with self.assertRaisesRegex(ValueError, 'Case-colliding'):
            t.validate_inventory(rows)

    def test_special_permissions_are_rejected(self):
        (self.root / 'Frameworks/binary').chmod(0o4755)
        with self.assertRaisesRegex(ValueError, 'Special permission'):
            t.tree_inventory(self.root)

    def test_rehashed_zip_wrong_mode_is_rejected(self):
        receipt = self.packed()
        bad = self.base / 'wrong-mode.zip'
        with zipfile.ZipFile(self.archive) as old, zipfile.ZipFile(bad, 'x') as new:
            for entry in old.infolist():
                raw = old.read(entry)
                if entry.filename == 'Frameworks/binary':
                    entry.external_attr = (stat.S_IFREG | 0o644) << 16
                new.writestr(entry, raw)
        receipt['archive_sha256'], receipt['archive_bytes'] = t.digest(bad), bad.stat().st_size
        with self.assertRaisesRegex(ValueError, 'mode differs'):
            t.inspect_archive(bad, receipt)

    def test_rehashed_zip_wrong_contents_is_rejected(self):
        receipt = self.packed()
        bad = self.base / 'wrong-content.zip'
        with zipfile.ZipFile(self.archive) as old, zipfile.ZipFile(bad, 'x') as new:
            for entry in old.infolist():
                raw = old.read(entry)
                if entry.filename == 'Frameworks/binary':
                    raw = b'X' * len(raw)
                new.writestr(entry, raw)
        receipt['archive_sha256'], receipt['archive_bytes'] = t.digest(bad), bad.stat().st_size
        with self.assertRaisesRegex(ValueError, 'bytes differ'):
            t.inspect_archive(bad, receipt)

    def test_duplicate_archive_member_is_rejected(self):
        receipt = self.packed()
        with zipfile.ZipFile(self.archive, 'a') as archive:
            archive.writestr('Frameworks/binary', b'duplicate')
        receipt['archive_sha256'], receipt['archive_bytes'] = t.digest(self.archive), self.archive.stat().st_size
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            t.inspect_archive(self.archive, receipt)

    def test_same_bytes_new_inode_is_not_same_physical_input(self):
        path = self.root / 'Frameworks/binary'
        before = t.physical_file(path)
        moved = path.with_name('preserved-original')
        path.rename(moved)
        path.write_bytes(moved.read_bytes())
        after = t.physical_file(path)
        self.assertEqual(before['sha256'], after['sha256'])
        self.assertNotEqual((before['device'], before['inode']), (after['device'], after['inode']))


class ProvenanceTests(unittest.TestCase):

    def test_original_empty_review_logs_keep_complete_controller_closure(self):
        value = contract(self)
        names = ['actual-predecessor.stderr.log', 'actual-source.stderr.log',
                 'focused.stdout.log', 'inverse.stderr.log']
        for name in names:
            path = Path(__file__).parent / 'SIGNING_SOURCE_REVIEW' / name
            raw = path.read_bytes()
            self.assertEqual(raw, b'')
            value['controller']['files'][
                'Tools/OriginalEditor/ApplicationRelease/SIGNING_SOURCE_REVIEW/' + name
            ] = {'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        self.assertIs(t.validate_contract(value), value)
        self.assertEqual(len(value['controller']['files']), 5)

    def test_empty_code_or_forged_empty_receipt_remains_rejected(self):
        empty = hashlib.sha256(b'').hexdigest()
        for name, size, checksum in [
                ('guard.py', 0, empty), ('profile.json', 0, empty),
                ('review.log', 0, 'a' * 64), ('review.log', -1, empty),
                ('review.log', False, empty)]:
            with self.subTest(name=name, size=size, checksum=checksum):
                value = contract(self)
                value['controller']['files'][
                    'Tools/OriginalEditor/ApplicationRelease/' + name
                ] = {'bytes': size, 'sha256': checksum}
                with self.assertRaisesRegex(ValueError, 'controller file closure'):
                    t.validate_contract(value)

    def test_separate_truthful_owners_admit_provenance_only(self):
        value = contract(self)
        self.assertEqual(t.validate_contract(value), value)
        h, r = pair(value)
        self.assertTrue(t.validate_phase_pair(h, r, value))
        self.assertFalse(h['native_stageb_qualified'])

    def test_same_mac_requires_independent_executions_and_roots(self):
        for field in ('execution_id', 'root', 'host', 'mode', 'independence', 'historical'):
            value = contract(self)
            if field == 'root':
                for key in ('root', 'work', 'evidence'):
                    value['consumer'][key] = value['compiler'][key]
            elif field == 'host':
                value['consumer']['host']['hostname'] = 'substituted'
            elif field == 'mode':
                del value['execution_mode']
            elif field == 'independence':
                value['physical_host_independence'] = True
            elif field == 'historical':
                value['historical_execution_id'] = value['consumer']['execution_id']
            else:
                value['consumer'][field] = value['compiler'][field]
            with self.subTest(field=field), self.assertRaises(ValueError):
                t.validate_contract(value)

    def test_consumer_cannot_read_compiler_files(self):
        value = contract(self)
        path = Path(value['compiler']['root']) / '.git/HEAD'
        path.write_text('fixture')
        with self.assertRaisesRegex(ValueError, 'Compiler input readable'):
            t.reject_fallbacks(value, consumer=True)

    def test_release_contract_cannot_reuse_debug_handoff(self):
        value = contract(self)
        h, r = pair(value)
        value['configuration'] = 'Release-Anytype'
        self.assertIs(t.validate_contract(value), value)
        with self.assertRaisesRegex(ValueError, 'handoff'):
            t.validate_phase_pair(h, r, value)

    def test_hosted_run_identity_rejected(self):
        value = contract(self)
        value['consumer']['execution_id'] = '46259857756'
        with self.assertRaises(ValueError):
            t.validate_contract(value)

    def test_owned_output_traversal_rejected(self):
        value = contract(self)
        value['consumer']['work'] += '/../elsewhere'
        with self.assertRaises(ValueError):
            t.validate_contract(value)

    def test_controller_outside_owned_prefix_rejected(self):
        value = contract(self)
        value['controller']['files']['Anytype/Sources/replacement.swift'] = {'bytes': 1, 'sha256': 'f' * 64}
        with self.assertRaises(ValueError):
            t.validate_contract(value)

    def test_different_handoff_cannot_be_replayed(self):
        value = contract(self)
        h, r = pair(value)
        r['handoff_sha256'] = 'f' * 64
        with self.assertRaisesRegex(ValueError, 'replay'):
            t.validate_phase_pair(h, r, value)

    def test_remote_owner_substitution_rejected(self):
        value = contract(self)
        h, r = pair(value)
        r['consumer'] = copy.deepcopy(r['consumer'])
        r['consumer']['execution_id'] = 'local-' + str(uuid.uuid4())
        with self.assertRaisesRegex(ValueError, 'substitution'):
            t.validate_phase_pair(h, r, value)

    def test_native_acceptance_cannot_be_granted_by_transport(self):
        value = contract(self)
        h, r = pair(value)
        r['native_stageb_qualified'] = True
        with self.assertRaisesRegex(ValueError, 'premature qualification'):
            t.validate_phase_pair(h, r, value)

    def test_both_actual_languages_required(self):
        value = contract(self)
        for languages in [[], ['en'], ['en', 'en'], ['he']]:
            h, r = pair(value)
            r['verified_runtime_observations'] = [{'language': s, 'status': 'ACTUAL_IMPORT_LINK_RESOURCE_RUNTIME_PASS'} for s in languages]
            with self.subTest(languages=languages), self.assertRaisesRegex(ValueError, 'Both original EN/HE'):
                t.validate_phase_pair(h, r, value)


class PhysicalCustodyTests(unittest.TestCase):
    def setUp(self):
        from application_split_admission import verify_physical_inputs
        self.verify = verify_physical_inputs
        self.tmp = tempfile.TemporaryDirectory()
        base = Path(self.tmp.name).resolve()
        self.original = base / 'producer-derived'
        self.preserved = base / 'producer-derived-preserved'
        self.preserved.mkdir()
        self.rows = []
        for number in range(12):
            path = self.preserved / ('input-' + str(number))
            path.write_bytes(('genuine compiled test input ' + str(number)).encode())
            self.rows.append({'role': 'symbol-graph' if number < 11 else 'swiftmodule',
                'original_path': str(self.original / path.name), **t.physical_file(path)})

    def tearDown(self):
        self.tmp.cleanup()

    def test_same_bytes_replacement_rejected_by_actual_finalization_guard(self):
        self.verify(self.rows)
        path = Path(self.rows[0]['path'])
        path.rename(path.with_name('preserved-original-input'))
        path.write_bytes(path.with_name('preserved-original-input').read_bytes())
        with self.assertRaisesRegex(ValueError, 'replaced, altered or retimed'):
            self.verify(self.rows)

    def test_retiming_without_byte_change_rejected(self):
        path = Path(self.rows[0]['path'])
        os.utime(path, ns=(path.stat().st_atime_ns, path.stat().st_mtime_ns - 1000000))
        with self.assertRaisesRegex(ValueError, 'retimed'):
            self.verify(self.rows)

    def test_recreated_original_fallback_rejected(self):
        self.original.mkdir()
        (self.original / Path(self.rows[0]['path']).name).write_bytes(b'fallback')
        with self.assertRaisesRegex(ValueError, 'fallback was recreated'):
            self.verify(self.rows)

    def test_build_signature_and_cleanup_all_required(self):
        value = contract(self)
        for field, bad in [('external_consumer_build', 'NOT_RUN'), ('signature_verified', False), ('cleanup_complete', False)]:
            h, r = pair(value)
            r[field] = bad
            with self.subTest(field=field), self.assertRaisesRegex(ValueError, 'incomplete'):
                t.validate_phase_pair(h, r, value)


class OriginalPreflightBindingTests(unittest.TestCase):
    def fixture(self):
        identity = {'source_sha': 'a' * 40, 'run_id': 'local-' + str(uuid.uuid4()),
                    'local_execution_sha256': 'b' * 64}
        runtime = {'identifier': 'com.apple.CoreSimulator.SimRuntime.iOS-27-2', 'version': '27.2'}
        preflight = {'status': 'PREFLIGHT_PASS_UI_NOT_RUN', 'source_sha': identity['source_sha'],
            'run_id': identity['run_id'], 'run_attempt': '1', 'producer_kind': 'local-mac',
            'local_execution_sha256': identity['local_execution_sha256'],
            'xcode': 'Xcode 27.2\nBuild version 27B52', 'host_architecture': 'arm64',
            'developer_dir': '/Applications/Xcode_27.2.app/Contents/Developer', 'selected': {}}
        inventory = {'devices': {runtime['identifier']: []}}
        for kind in ['ipad', 'iphone']:
            udid = str(uuid.uuid4()).upper()
            name = 'Pinkha-UI27-' + identity['run_id'] + '-' + kind
            device = {'identifier': 'test.' + kind}
            preflight['selected'][kind] = {'udid': udid, 'name': name, 'runtime': runtime, 'device': device}
            inventory['devices'][runtime['identifier']].append({'udid': udid, 'name': name,
                'deviceTypeIdentifier': device['identifier'], 'state': 'Shutdown', 'isAvailable': True})
        return preflight, identity, inventory

    def test_original_preparer_devices_are_admitted_without_second_creation(self):
        from application_split_admission import validate_compiler_preflight
        value, identity, observed = self.fixture()
        self.assertEqual(validate_compiler_preflight(value, identity, observed), value)

    def test_prior_owner_or_changed_live_device_rejected(self):
        from application_split_admission import validate_compiler_preflight
        for field, bad in [('run_id', 'local-' + str(uuid.uuid4())), ('local_execution_sha256', 'c' * 64),
                           ('developer_dir', '/Applications/OtherXcode.app/Contents/Developer')]:
            value, identity, observed = self.fixture()
            value[field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_compiler_preflight(value, identity, observed)
        for field, bad in [('name', 'peer-device'), ('state', 'Booted'), ('deviceTypeIdentifier', 'peer.type')]:
            value, identity, observed = self.fixture()
            observed['devices'][next(iter(observed['devices']))][0][field] = bad
            with self.subTest(field=field), self.assertRaises(ValueError):
                validate_compiler_preflight(value, identity, observed)


if __name__ == '__main__':
    unittest.main(verbosity=2)
