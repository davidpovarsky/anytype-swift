"""Filesystem/Git controls for the exact prepared Hanlin declaration adapter.

These synthetic compiler receipts exercise source/closure validation only. They
do not compile a framework, simulate a native run, or grant SDK acceptance.
The seven declaration bytes themselves come from the actual pinned Git object.
"""
import argparse
from contextlib import contextmanager
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE))
from clang_product_closure import MANIFEST, read_clang_imports
from hosted_clang_product_closure import export_clang_declarations
from hosted_hanlin_clang import (
    HanlinDeclarations, PIN_PATH, REVISION, retain_actual_clang_inputs,
)
import hosted_hanlin_clang

PARSER = argparse.ArgumentParser(__doc__)
PARSER.add_argument('--source-git-dir', type=Path, required=True)
PARSER.add_argument('--work', type=Path, required=True)
PARSER.add_argument('--evidence', type=Path, required=True)
ARGS = PARSER.parse_args()
ARGS.work.mkdir(parents=True, exist_ok=True)


def git(root, *args, input=None):
    return subprocess.check_output(['git', '-C', str(root), *args], input=input,
                                   stderr=subprocess.PIPE).decode().strip()


def put(path, raw):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(raw if isinstance(raw, bytes) else raw.encode())


@contextmanager
def fixture(configuration='Debug-Anytype', platform='iphonesimulator'):
    with tempfile.TemporaryDirectory(prefix='clang-control-', dir=ARGS.work) as temporary:
        root = Path(temporary)
        canonical = root / 'build/hanlin-source'
        canonical.parent.mkdir()
        subprocess.run(['git', 'clone', '--shared', '--no-checkout', '--quiet',
                        str(ARGS.source_git_dir), str(canonical)], check=True,
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        git(canonical, 'sparse-checkout', 'init', '--no-cone')
        pin_raw = (HERE / 'HostedSDK/hanlin-clang-source.json').read_bytes()
        pin = json.loads(pin_raw)
        git(canonical, 'sparse-checkout', 'set', '--no-cone', '--stdin',
            input=('\n'.join('/' + p for p in pin['declarations']) + '\n').encode())
        git(canonical, 'checkout', '--detach', '--quiet', REVISION)
        for name in ['source.json', 'prepare_sdk.py']:
            put(root / 'Tools/Hanlin' / name, (HERE.parent / 'Hanlin' / name).read_bytes())
        put(root / PIN_PATH, pin_raw)
        original = json.loads((root / 'Tools/Hanlin/source.json').read_bytes())
        prepared = root / 'Dependencies/Hanlin'
        for name in pin['declarations']:
            put(prepared / name, (canonical / name).read_bytes())
        marker = {'revision': REVISION, 'files': {p: v['sha256'] for p, v in pin['declarations'].items()},
                  'assistantCapabilities': original['assistantCapabilities'],
                  'nativeInputs': {'catalogSHA256': original['assistantCapabilities']['nativeCatalogSHA256']}}
        put(prepared / '.pinkha-source.json', json.dumps(marker))
        work = root / 'build/fixture-work'
        derived, exported, evidence = work / 'producer-derived', work / 'distribution', root / 'evidence'
        exported.mkdir(parents=True)
        evidence.mkdir()
        package = derived / 'SourcePackages/checkouts/FixturePackage'
        package.mkdir(parents=True)
        git(package, 'init', '--quiet')
        git(package, 'config', 'user.name', 'Synthetic Clang Control')
        git(package, 'config', 'user.email', 'control.invalid@example.invalid')
        put(package / 'include/Fixture.h', '#pragma once\nint fixture(void);\n')
        put(package / 'include/module.modulemap', 'module Fixture { header "Fixture.h" export * }\n')
        git(package, 'add', '.')
        git(package, 'commit', '--quiet', '-m', 'Synthetic declaration fixture only')
        revision = git(package, 'rev-parse', 'HEAD')
        lock = root / 'Anytype.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved'
        put(lock, json.dumps({'pins': [{'identity': 'fixture-package', 'state': {'revision': revision}}]}))
        put(derived / 'SourcePackages/workspace-state.json', json.dumps({'object': {'dependencies': [
            {'packageRef': {'identity': 'fixture-package'}, 'subpath': 'FixturePackage',
             'state': {'name': 'sourceControlCheckout', 'checkoutState': {'revision': revision}}}]}}))
        generated = derived / ('Build/Intermediates.noindex/GeneratedModuleMaps-' + platform)
        stream = prepared / 'Packages/IOSSystemLite/Sources/IOSSystemStreamBridge/include/IOSSystemStreamBridge.h'
        put(generated / 'IOSSystemStreamBridge.modulemap',
            'module IOSSystemStreamBridge { header "' + str(stream) + '" export * }\n')
        product = derived / ('Build/Products/' + configuration + '-' + platform)
        product.mkdir(parents=True)
        maps = [package / 'include/module.modulemap', generated / 'IOSSystemStreamBridge.modulemap',
                *[prepared / p for p in pin['module_maps']]]
        includes = [package / 'include', *[prepared / p for p in pin['header_search_paths']], product / 'include']
        arguments = []
        for path in maps:
            arguments += ['-Xcc', '-fmodule-map-file=' + str(path)]
        for path in includes:
            arguments += ['-Xcc', '-I' + str(path)]
        source = {'head_sha': '1' * 40, 'run_id': '1', 'run_attempt': '1',
                  'assistant_dependency_source': {'hanlin_source': REVISION}}
        collection = {'status': 'ACTUAL_COMPILER_FULL_GRAPHS_COLLECTED_SURFACE_NOT_YET_VERIFIED',
                      'module': 'AnytypeOriginalEditor', 'source_sha': source['head_sha'],
                      'run_id': '1', 'run_attempt': '1', 'compiler_arguments': arguments,
                      'target': 'arm64-apple-ios27.0' + ('-simulator' if platform == 'iphonesimulator' else ''),
                      'configuration': configuration, 'platform': platform,
                      'compiler_line_sha256': '2' * 64,
                      'build_started_at': 'SYNTHETIC_CONTROL_NO_BUILD',
                      'build_finished_at': 'SYNTHETIC_CONTROL_NO_BUILD'}
        yield {'root': root, 'canonical': canonical, 'prepared': prepared, 'pin': pin,
               'derived': derived, 'exported': exported, 'evidence': evidence, 'lock': lock,
               'source': source, 'collection': collection, 'maps': maps,
               'configuration': configuration, 'platform': platform}


def admit(f):
    return HanlinDeclarations(f['derived'], f['exported'], f['collection'], f['source'], f['lock'])


def retain(f):
    return retain_actual_clang_inputs(f['derived'], f['collection'], f['source'], f['lock'],
                                     f['evidence'], f['configuration'], f['platform'])


def export(f):
    if f['configuration'] == 'Debug-Anytype':
        return export_clang_declarations(f['derived'], f['exported'], f['collection'], f['source'], f['lock'])
    spec = importlib.util.spec_from_file_location('fixture_release_clang', HERE / 'HostedRelease/release_clang.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.export_clang_declarations(f['derived'], f['exported'], f['collection'],
                                            f['source'], f['lock'], f['platform'])


class Controls(unittest.TestCase):
    def assert_refused(self, mutate):
        with fixture() as f:
            mutate(f)
            with self.assertRaises((ValueError, RuntimeError, FileNotFoundError)):
                admit(f)

    def positive(self, configuration, platform):
        with fixture(configuration, platform) as f:
            kept = retain(f)
            self.assertEqual(kept['status'], 'ACTUAL_CLANG_INPUT_BYTES_RETAINED_NOT_QUALIFIED')
            self.assertEqual(len(kept['actual_module_maps']), 4)
            result = export(f)
            self.assertEqual(len(result['module_maps']), 4)
            self.assertEqual(len(result['files']), 10)
            local = result['packages']['hanlin-ai-prepared']
            self.assertEqual(local['revision'], REVISION)
            self.assertEqual(len(local['original_tracked_declarations']), 7)
            self.assertEqual(result['prepared_local_hanlin_source']['declarations'].keys(),
                             f['pin']['declarations'].keys())
            expected = {k: result[k] for k in ['source_sha', 'run_id', 'run_attempt', 'original_package_lock_sha256']}
            expected['manifest_sha256'] = hashlib.sha256((f['exported'] / MANIFEST).read_bytes()).hexdigest()
            admitted = read_clang_imports(f['exported'], expected)
            self.assertEqual(admitted['module_maps'], result['module_maps'])
            self.assertEqual(admitted['header_search_paths'], result['header_search_paths'])
            self.assertEqual(len(result['absent_original_product_header_roots']), 1)

    def test_debug_real_git_declarations_original_reader(self):
        self.positive('Debug-Anytype', 'iphonesimulator')

    def test_release_simulator_real_git_declarations_original_reader(self):
        self.positive('Release-Anytype', 'iphonesimulator')

    def test_release_device_real_git_declarations_original_reader(self):
        self.positive('Release-Anytype', 'iphoneos')

    def test_changed_prepared_header(self):
        self.assert_refused(lambda f: put(f['prepared'] / f['pin']['headers'][0], 'altered'))

    def test_changed_preparation_helper(self):
        self.assert_refused(lambda f: put(f['root'] / 'Tools/Hanlin/prepare_sdk.py', '# altered\n'))

    def test_extra_header_in_reviewed_root(self):
        self.assert_refused(lambda f: put(f['prepared'] / f['pin']['header_search_paths'][0] / 'Other.h', 'void other(void);'))

    def test_unreviewed_local_module(self):
        def mutate(f):
            other = f['prepared'] / 'Other/module.modulemap'
            put(other, 'module Other { header "Other.h" }')
            f['collection']['compiler_arguments'] += ['-Xcc', '-fmodule-map-file=' + str(other)]
        self.assert_refused(mutate)

    def test_unreviewed_local_include(self):
        self.assert_refused(lambda f: f['collection']['compiler_arguments'].extend(
            ['-Xcc', '-I' + str(f['prepared'] / 'Other')]))

    def test_prepared_header_alias(self):
        def mutate(f):
            path = f['prepared'] / f['pin']['headers'][0]
            path.unlink()
            path.symlink_to(f['canonical'] / f['pin']['headers'][0])
        self.assert_refused(mutate)

    def test_changed_canonical_git_file(self):
        self.assert_refused(lambda f: put(f['canonical'] / f['pin']['headers'][0], 'dirty canonical'))

    def test_canonical_untracked_file(self):
        self.assert_refused(lambda f: put(f['canonical'] / 'untracked-clang-control.h', 'untracked'))

    def test_prepared_marker_wrong_revision(self):
        def mutate(f):
            path = f['prepared'] / '.pinkha-source.json'
            marker = json.loads(path.read_bytes())
            marker['revision'] = '0' * 40
            put(path, json.dumps(marker))
        self.assert_refused(mutate)

    def test_source_observation_wrong_hanlin(self):
        self.assert_refused(lambda f: f['source']['assistant_dependency_source'].update(hanlin_source='0' * 40))

    def test_all_raw_maps_survive_root_admission_refusal(self):
        with fixture() as f:
            rogue = f['root'] / 'unadmitted/module.modulemap'
            put(rogue, 'module Unadmitted { header "not-exported.h" }\n')
            f['collection']['compiler_arguments'] += ['-Xcc', '-fmodule-map-file=' + str(rogue)]
            receipt = retain(f)
            self.assertEqual(len(receipt['actual_module_maps']), 5)
            with self.assertRaisesRegex(ValueError, 'outside the package/build closure'):
                export(f)
            record = receipt['actual_module_maps'][-1]
            retained = f['evidence'] / 'actual-clang-inputs' / record['retained_path']
            self.assertEqual(retained.read_bytes(), rogue.read_bytes())
            self.assertFalse(receipt['consumer_or_native_qualification'])

    def test_partial_retention_preserves_earlier_map_bytes(self):
        with fixture() as f:
            missing = f['root'] / 'absent/module.modulemap'
            f['collection']['compiler_arguments'] += ['-Xcc', '-fmodule-map-file=' + str(missing)]
            with self.assertRaises(FileNotFoundError):
                retain(f)
            receipt = json.loads((f['evidence'] / 'actual-clang-inputs/RETENTION.json').read_bytes())
            self.assertEqual(receipt['status'], 'PARTIAL_RAW_CLANG_INPUT_RETENTION_NOT_QUALIFIED')
            self.assertEqual(len(receipt['actual_module_maps']), 4)

    def test_original_consumer_rejects_changed_export(self):
        with fixture() as f:
            result = export(f)
            expected = {k: result[k] for k in ['source_sha', 'run_id', 'run_attempt', 'original_package_lock_sha256']}
            expected['manifest_sha256'] = hashlib.sha256((f['exported'] / MANIFEST).read_bytes()).hexdigest()
            put(f['exported'] / result['module_maps'][-1], 'changed export')
            with self.assertRaisesRegex(ValueError, 'declaration differs'):
                read_clang_imports(f['exported'], expected)

    def test_raw_retention_rejects_different_compiler_identity(self):
        with fixture() as f:
            f['collection']['run_id'] = '2'
            with self.assertRaisesRegex(ValueError, 'source/run identity differs'):
                retain(f)
            self.assertFalse((f['evidence'] / 'actual-clang-inputs').exists())

    def test_package_retention_budget_checked_before_write(self):
        with fixture() as f:
            package = f['derived'] / 'SourcePackages/checkouts/FixturePackage'
            put(package / 'include/Extra.h', '#pragma once\nint second_fixture(void);\n')
            git(package, 'add', '.')
            git(package, 'commit', '--quiet', '-m', 'Second synthetic declaration')
            revision = git(package, 'rev-parse', 'HEAD')
            lock = json.loads(f['lock'].read_bytes())
            lock['pins'][0]['state']['revision'] = revision
            put(f['lock'], json.dumps(lock))
            workspace = f['derived'] / 'SourcePackages/workspace-state.json'
            state = json.loads(workspace.read_bytes())
            state['object']['dependencies'][0]['state']['checkoutState']['revision'] = revision
            put(workspace, json.dumps(state))
            first_inputs = sum(p.stat().st_size for p in f['maps']) + f['lock'].stat().st_size + workspace.stat().st_size
            headers = sorted((package / 'include').glob('*.h'))
            budget = first_inputs + sum(p.stat().st_size for p in headers) - 1
            with patch.object(hosted_hanlin_clang, 'MAX_RETENTION_BYTES', budget):
                with self.assertRaisesRegex(ValueError, 'remaining aggregate retention budget'):
                    retain(f)
            directory = f['evidence'] / 'actual-clang-inputs'
            receipt = json.loads((directory / 'RETENTION.json').read_bytes())
            self.assertEqual(receipt['status'], 'PARTIAL_RAW_CLANG_INPUT_RETENTION_NOT_QUALIFIED')
            self.assertLessEqual(sum(p['bytes'] for p in receipt['retained_files']), budget)
            self.assertTrue((directory / 'Packages/FixturePackage/include' / headers[0].name).exists())
            self.assertFalse((directory / 'Packages/FixturePackage/include' / headers[1].name).exists())


suite = unittest.defaultTestLoader.loadTestsFromTestCase(Controls)
result = unittest.TextTestRunner(verbosity=2).run(suite)
report = {'schema': 'otzaria.prepared-hanlin-clang-mechanical-controls/1',
          'status': 'PASS' if result.wasSuccessful() else 'FAIL', 'tests_run': result.testsRun,
          'failures': len(result.failures), 'errors': len(result.errors), 'skipped': len(result.skipped),
          'scope': 'SYNTHETIC_COMPILER_CONTEXT_WITH_ACTUAL_PINNED_GIT_DECLARATIONS',
          'actual_hanlin_revision': REVISION, 'actual_framework_builds': 0,
          'native_tests_replayed': 0, 'sdk_acceptance': False}
ARGS.evidence.parent.mkdir(parents=True, exist_ok=True)
ARGS.evidence.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n')
print(json.dumps(report))
raise SystemExit(0 if result.wasSuccessful() else 1)
