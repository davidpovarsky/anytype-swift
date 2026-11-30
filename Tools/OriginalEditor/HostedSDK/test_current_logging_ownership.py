"""Explicit source/identity/symbol controls; synthetic images grant no native credit."""
import hashlib
import importlib.util
import json
from pathlib import Path
import plistlib
import struct
import subprocess
import sys
import tempfile
import types
import unittest
from unittest import mock

import hosted_logging_ownership as profile
from HostedSDK import verify_hosted_framework_ownership as current
from SharedRuntime import verify_framework_ownership as historical


ROOT = Path(__file__).resolve().parents[3]


def original_bytes(relative):
    path = ROOT / relative
    if path.is_file():
        return path.read_bytes()
    return subprocess.check_output(['git', '-C', str(ROOT), 'show', 'HEAD:' + relative])


def image_bytes(name, *, link=None, link_command=0xC):
    """A deliberately synthetic header, never an SDK product."""
    entries = [(0xD, '@rpath/' + name + '.framework/' + name)]
    if link:
        entries.append((link_command, link))
    commands = []
    for command, value in entries:
        encoded = value.encode() + b'\0'
        length = (24 + len(encoded) + 7) // 8 * 8
        commands.append(struct.pack('<6I', command, length, 24, 0, 0, 0)
                        + encoded + bytes(length - 24 - len(encoded)))
    body = b''.join(commands)
    return struct.pack('<8I', 0xFEEDFACF, 0x100000C, 0, 6, len(commands), len(body), 0, 0) + body


class CurrentLoggingProfileControls(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()
        self.distribution = self.root / 'build/explicit-synthetic-distribution'
        for relative in (profile.SEAL_PATH, 'Modules/Logger/Package.swift'):
            path = self.root / relative
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(original_bytes(relative))
        self.package = json.loads((self.root / profile.SEAL_PATH).read_bytes())['package']
        self.lock = self.distribution / 'SourceProvenance/Original-Package.resolved'
        self.lock.parent.mkdir(parents=True)
        self.lock.write_text(json.dumps({'pins': [self.package]}))
        self.pins = {'swift-log': dict(profile.LOGGING_PIN)}
        self.binaries = {}
        self.install = '@rpath/' + profile.LOGGING_OWNER + '.framework/' + profile.LOGGING_OWNER
        for name, identifier in ((profile.LOGGING_OWNER, 'swift-log.Logging'), ('Logger', 'logger.Logger'),
                                 (current.EDITOR, 'org.otzaria.anytype.original-editor')):
            directory = self.distribution / 'Frameworks' / (name + '.framework')
            directory.mkdir(parents=True)
            (directory / 'Info.plist').write_bytes(plistlib.dumps({'CFBundleExecutable': name,
                'CFBundleIdentifier': identifier, 'CFBundlePackageType': 'FMWK'}))
            binary = directory / name
            binary.write_bytes(image_bytes(name, link=self.install if name != profile.LOGGING_OWNER else None))
            self.bind(binary)

    def bind(self, path):
        self.binaries[path.name] = {'path': path.relative_to(self.distribution).as_posix(),
                                    'sha256': hashlib.sha256(path.read_bytes()).hexdigest()}

    def observe(self):
        return profile.observe_current_logging_product(self.root, self.distribution, self.pins, self.binaries)

    def test_complete_explicit_profile_has_no_native_acceptance(self):
        value = self.observe()
        self.assertEqual(value['schema'], profile.PROFILE)
        self.assertEqual(value['dependency_module_owners'], {'Logging': profile.LOGGING_OWNER})
        self.assertEqual(len(value['required_load_edges']), 2)
        self.assertIs(value['acceptance_granted'], False)

    def test_actual_lock_rejects_wrong_revision_duplicate_and_foreign_repository(self):
        for mutation in ('revision', 'duplicate', 'repository'):
            with self.subTest(mutation=mutation):
                package = json.loads(json.dumps(self.package))
                if mutation == 'revision':
                    package['state']['revision'] = '0' * 40
                if mutation == 'repository':
                    package['location'] = 'https://example.invalid/unreviewed.git'
                self.lock.write_text(json.dumps({'pins': [package] * (2 if mutation == 'duplicate' else 1)}))
                with self.assertRaisesRegex(ValueError, 'immutable revision'):
                    self.observe()

    def test_supplied_pin_cannot_replace_actual_lock(self):
        self.pins['swift-log']['revision'] = '0' * 40
        with self.assertRaisesRegex(ValueError, 'immutable revision'):
            self.observe()

    def test_original_logger_declaration_cannot_change(self):
        (self.root / 'Modules/Logger/Package.swift').write_text('changed')
        with self.assertRaisesRegex(ValueError, 'dependency declaration'):
            self.observe()

    def test_existing_observation_cannot_be_rewritten(self):
        (self.root / profile.SEAL_PATH).write_text('{}')
        with self.assertRaisesRegex(ValueError, 'seal changed'):
            self.observe()

    def test_bundle_identifier_executable_and_type_are_exact(self):
        path = self.distribution / 'Frameworks' / (profile.LOGGING_OWNER + '.framework') / 'Info.plist'
        original = plistlib.loads(path.read_bytes())
        for field in ('CFBundleIdentifier', 'CFBundleExecutable', 'CFBundlePackageType'):
            with self.subTest(field=field):
                changed = dict(original)
                changed[field] = 'unreviewed'
                path.write_bytes(plistlib.dumps(changed))
                with self.assertRaisesRegex(ValueError, 'framework identity'):
                    self.observe()

    def test_topology_must_bind_actual_symbol_scanned_bytes(self):
        self.binaries['Logger']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'symbol-scanned'):
            self.observe()

    def test_both_consumers_require_strong_exact_load_edges(self):
        for consumer in ('Logger', current.EDITOR):
            path = self.distribution / 'Frameworks' / (consumer + '.framework') / consumer
            original = path.read_bytes()
            for kind in ('weak', 'missing', 'wrong-image'):
                with self.subTest(consumer=consumer, kind=kind):
                    link = None if kind == 'missing' else self.install
                    if kind == 'wrong-image':
                        link = '@rpath/Logging_UNREVIEWED.framework/Logging_UNREVIEWED'
                    path.write_bytes(image_bytes(consumer, link=link,
                                                 link_command=0x80000018 if kind == 'weak' else 0xC))
                    self.bind(path)
                    with self.assertRaisesRegex(ValueError, 'strongly load'):
                        self.observe()
            path.write_bytes(original)
            self.bind(path)

    def test_install_identity_cannot_differ_from_exact_product(self):
        path = self.distribution / 'Frameworks' / (profile.LOGGING_OWNER + '.framework') / profile.LOGGING_OWNER
        path.write_bytes(image_bytes('Logging_UNREVIEWED'))
        self.bind(path)
        with self.assertRaisesRegex(ValueError, 'install identity'):
            self.observe()

    def test_header_rejects_static_truncated_and_malformed_commands(self):
        valid = image_bytes('ExplicitControl')
        static = bytearray(valid)
        struct.pack_into('<I', static, 12, 1)
        malformed = bytearray(valid)
        struct.pack_into('<I', malformed, 36, 7)
        for data in (bytes(static), valid[:-1], bytes(malformed)):
            with self.assertRaises(ValueError):
                profile.parse_dylib_commands(data)


class CurrentSymbolControls(unittest.TestCase):
    def fixture(self):
        return {current.RUNTIME: {'_OBJC_CLASS_$_' + c for c in current.FIREBASE_CLASSES},
                current.EDITOR: {'_OBJC_CLASS_$_MTMathUILabel', '_cmark_parse_document',
                    *{'_$s' + str(len(m)) + m + 'ExplicitSyntheticFunction' for m in current.HOST_PRODUCTS}},
                profile.LOGGING_OWNER: {'_$s7LoggingExplicitSyntheticFunction'},
                'Logger': set(), 'external-consumer-0': {'_main'}}

    def test_exact_current_owner_preserves_all_thirteen_host_products(self):
        value = current.verify_definitions(self.fixture())
        self.assertEqual(len(current.HOST_PRODUCTS), 13)
        self.assertEqual(value['required_module_owners']['Logging'], profile.LOGGING_OWNER)
        self.assertNotIn('status', value)

    def test_logging_duplicate_in_any_consumer_is_rejected(self):
        for consumer in ('Logger', current.EDITOR, 'external-consumer-0'):
            with self.subTest(consumer=consumer):
                symbols = self.fixture()
                symbols[consumer].update(symbols[profile.LOGGING_OWNER])
                with self.assertRaisesRegex(ValueError, 'wrong/multiple providers'):
                    current.verify_definitions(symbols)

    def test_logging_cannot_move_to_old_arbitrary_or_similar_owner(self):
        for owner in ('Logger', 'Unreviewed', 'Logging_OTHER_PackageProduct'):
            with self.subTest(owner=owner):
                symbols = self.fixture()
                symbols[owner] = symbols.pop(profile.LOGGING_OWNER)
                with self.assertRaisesRegex(ValueError, 'wrong/multiple providers'):
                    current.verify_definitions(symbols)

    def test_missing_logging_or_hanlin_implementation_is_rejected(self):
        for target in ('Logging', 'AI_Hanlin'):
            with self.subTest(target=target):
                symbols = self.fixture()
                if target == 'Logging':
                    symbols.pop(profile.LOGGING_OWNER)
                else:
                    symbols[current.EDITOR] = {x for x in symbols[current.EDITOR] if 'AI_Hanlin' not in x}
                with self.assertRaisesRegex(ValueError, 'no exported implementation'):
                    current.verify_definitions(symbols)

    def test_existing_firebase_and_editor_singletons_remain_strict(self):
        for symbol in ('_OBJC_CLASS_$_FIRApp', '_cmark_parse_document'):
            with self.subTest(symbol=symbol):
                symbols = self.fixture()
                symbols['external-consumer-0'].add(symbol)
                with self.assertRaisesRegex(ValueError, 'wrong/multiple providers'):
                    current.verify_definitions(symbols)

    def test_historical_default_is_unchanged_and_rejects_current_product(self):
        self.assertEqual(historical.DEPENDENCY_MODULE_OWNERS, {'Logging': 'Logger'})
        with self.assertRaises(ValueError):
            historical.verify_definitions(self.fixture())
        symbols = self.fixture()
        symbols['Logger'] = symbols.pop(profile.LOGGING_OWNER)
        self.assertEqual(historical.verify_definitions(symbols)['required_module_owners']['Logging'], 'Logger')

    def test_release_import_uses_current_checker_even_with_historical_short_name(self):
        path = ROOT / 'Tools/OriginalEditor/HostedRelease/release_ownership.py'
        with mock.patch.dict(sys.modules, {'verify_framework_ownership': types.ModuleType('poisoned_historical_name')}):
            with mock.patch.object(sys, 'path', [str(path.parent), *sys.path]):
                spec = importlib.util.spec_from_file_location('explicit_current_release_import_control', path)
                module = importlib.util.module_from_spec(spec)
                spec.loader.exec_module(module)
        self.assertIs(module.verify_definitions, current.verify_definitions)
        self.assertIs(module.observe_current_logging_product, profile.observe_current_logging_product)


if __name__ == '__main__':
    unittest.main()
