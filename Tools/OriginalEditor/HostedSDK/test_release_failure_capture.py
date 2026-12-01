"""Focused POSIX controls for Release failure custody; no native SDK credit."""
import ast
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'HostedRelease'))
import release_consumer_failure_capture as capture


class ReleaseCaptureTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.home = Path(self.temp.name).resolve()
        self.addCleanup(patch.stopall)
        patch.object(Path, 'home', return_value=self.home).start()
        patch.dict(os.environ, {'GITHUB_SHA': 'a' * 40, 'GITHUB_RUN_ID': '12345',
                               'GITHUB_RUN_ATTEMPT': '1'}).start()
        self.assertFalse(os.environ.get('OTZARIA_LOCAL_EXECUTION'))
        self.udid = str(uuid.uuid4()).upper()
        self.evidence = self.home / 'evidence'
        self.evidence.mkdir()
        self.app = (self.home / 'Library/Developer/CoreSimulator/Devices' / self.udid
                    / 'data/Containers/Bundle/Application' / str(uuid.uuid4()).upper()
                    / 'OriginalEditorConsumer.app')
        self.app.mkdir(parents=True)
        (self.app / 'Info.plist').write_bytes(plistlib.dumps({
            'CFBundleIdentifier': capture.BUNDLE_ID,
            'CFBundleExecutable': capture.EXECUTABLE}))
        (self.app / capture.EXECUTABLE).write_bytes(b'SYNTHETIC_CONTROL_NOT_EXECUTABLE\n')
        self.data = (self.home / 'Library/Developer/CoreSimulator/Devices' / self.udid
                     / 'data/Containers/Data/Application' / str(uuid.uuid4()).upper())
        (self.data / 'Documents').mkdir(parents=True)
        self.preflight = {'status': 'PREFLIGHT_PASS_UI_NOT_RUN', 'source_sha': 'a' * 40,
                          'run_id': '12345', 'run_attempt': '1',
                          'selected': {'ipad': {'udid': self.udid,
                                      'name': 'OriginalEditor-Release-12345-ipad'}}}
        self.help = 'Usage: simctl launch [--stdout=<path>] [--stderr=<path>]\n'
        self.argv = ['xcrun', 'simctl', 'launch', '--terminate-running-process',
                     self.udid, capture.BUNDLE_ID, '--original-editor-nonce',
                     str(uuid.uuid4()).upper(), '-AppleLanguages', '(en)',
                     '-AppleLocale', 'en_US']

    def prepare(self):
        return capture.prepare_launch_capture(
            self.evidence, self.preflight, str(self.app), self.argv, 'en', self.help)

    def terminal(self, launch, returncode=-15, timed_out=True):
        now = datetime.now(timezone.utc).isoformat()
        for stream in ('stdout', 'stderr'):
            (self.evidence / ('consumer-en-launch.' + stream + '.log')).write_bytes(b'')
        record = {'command': launch, 'returncode': returncode, 'timed_out': timed_out,
                  'started_at': now, 'finished_at': now, 'owned_group_drained': True,
                  'stdout_sha256': hashlib.sha256(b'').hexdigest(),
                  'stderr_sha256': hashlib.sha256(b'').hexdigest()}
        (self.evidence / 'consumer-en-launch.command.json').write_text(json.dumps(record))

    def test_adapter_is_exact_original_except_actual_owner_name(self):
        raw = (ROOT / 'HostedRelease/release_consumer_failure_capture.py').read_bytes()
        original = (ROOT / 'consumer_failure_capture.py').read_bytes()
        self.assertEqual(hashlib.sha256(original).hexdigest(),
                         '25e789e19f15b62bc2fa48d3ea94d8fff4ea2b64d04c3483f47fbec8d4a48568')
        before = b"'Pinkha-UI27-' + preflight['run_id'] + '-ipad'"
        after = b"'OriginalEditor-Release-' + preflight['run_id'] + '-ipad'"
        self.assertEqual(raw.count(after), 1)
        self.assertEqual(raw.replace(after, before), original)

    def test_release_request_works_with_unchanged_capture_contract(self):
        launch, request = self.prepare()
        self.assertEqual(launch[:3] + launch[5:], self.argv)
        self.terminal(launch)
        observed = capture.collect_failure(request)
        self.assertFalse(observed['runtime_authority'])
        self.assertEqual(observed['launch_returncode'], -15)
        self.assertTrue(observed['launch_timed_out'])
        self.assertEqual(observed['crash_reports'], [])
        self.assertEqual(set(observed['streams']),
                         {'application_stdout', 'application_stderr', 'simctl_stdout', 'simctl_stderr'})
        self.assertTrue(all(row['bytes'] == 0 for row in observed['streams'].values()))

    def test_debug_or_foreign_owner_is_not_relabelled(self):
        for name in ('Pinkha-UI27-12345-ipad', 'OriginalEditor-Release-999-ipad'):
            with self.subTest(name=name):
                self.preflight['selected']['ipad']['name'] = name
                with self.assertRaisesRegex(RuntimeError, 'exact producer-owned simulator'):
                    self.prepare()
                self.assertFalse((self.evidence / 'consumer-failure-capture').exists())

    def test_foreign_source_or_run_refuses_before_capture_files(self):
        for field, bad in (('source_sha', 'b' * 40), ('run_id', '999')):
            with self.subTest(field=field):
                valid = self.preflight[field]
                self.preflight[field] = bad
                with self.assertRaisesRegex(RuntimeError, 'Capture producer differs'):
                    self.prepare()
                self.preflight[field] = valid
                self.assertFalse((self.evidence / 'consumer-failure-capture').exists())

    def run_caller(self, primary, capture_error=None, oracle_error=False, receipt=None, service_error=None):
        """Execute the actual caller AST with explicit synthetic OS boundaries."""
        source = (ROOT / 'HostedRelease/run_release.py').read_text()
        node = next(n for n in ast.parse(source).body
                    if isinstance(n, ast.FunctionDef) and n.name == 'actual_resource_runs')
        module = ast.Module(body=[node], type_ignores=[])
        calls = []
        observation = types.ModuleType('framework_products')
        def verify(*args):
            if oracle_error:
                raise primary
            self.fail('No successful native observation exists in this control')
        observation.verify_observation = verify
        install = types.ModuleType('hosted_consumer_install')
        install.boot_owned_consumer_simulator = lambda *a, **k: None
        install.install_signed_consumer = lambda *a, **k: None
        services = types.ModuleType('release_launch_services')
        service_calls = []
        def collect_services(*args):
            service_calls.append(args)
            if service_error is not None:
                raise service_error
        services.capture_launch_service_events = collect_services
        def command(argv, cwd, evidence, name, timeout):
            calls.append((name, list(map(str, argv)), timeout))
            if name == 'consumer-app-container':
                return str(self.app)
            if name == 'consumer-data-container':
                return str(self.data)
            if name == 'actual-simctl-launch-help':
                (self.evidence / (name + '.stderr.log')).write_text('')
                return self.help
            if name == 'consumer-en-launch':
                self.terminal(argv, returncode=0 if oracle_error else -15,
                              timed_out=not oracle_error)
                if oracle_error:
                    nonce = argv[argv.index('--original-editor-nonce') + 1]
                    (self.data / 'Documents' / ('original-editor-' + nonce + '.json')).write_text('{}')
                    return 'SYNTHETIC_LAUNCH_BOUNDARY'
                raise primary
            if name == 'consumer-en-failure-capture':
                if capture_error is not None:
                    raise capture_error
                capture.collect_failure(Path(argv[-1]))
                return 'SYNTHETIC_CAPTURE_BOUNDARY'
            self.fail('Unexpected command: ' + name)
        namespace = {'Path': Path, 'uuid': uuid, 'time': time, 'json': json, 'sys': sys,
                     'command': command, 'require': capture.require,
                     'write': lambda p, v: p.write_text(json.dumps(v))}
        exec(compile(module, str(ROOT / 'HostedRelease/run_release.py'), 'exec'), namespace)
        if receipt is None:
            receipt = {'verified_runtime_observations': []}
        with patch.dict(sys.modules, {'framework_products': observation,
                                     'hosted_consumer_install': install,
                                     'release_launch_services': services}):
            try:
                namespace['actual_resource_runs'](
                    ROOT.parent.parent, self.evidence, self.home / 'quarantined',
                    self.app, self.preflight, object(), receipt)
            except BaseException as caught:
                self.assertIs(caught, primary)
            else:
                self.fail('Original failure was not rethrown')
        self.assertEqual([n for n, _, _ in calls][-2:],
                         ['consumer-en-launch', 'consumer-en-failure-capture'])
        self.assertEqual([t for n, _, t in calls if n in
                          ('consumer-en-launch', 'consumer-en-failure-capture')], [30, 30])
        self.assertEqual(receipt['verified_runtime_observations'], [])
        self.assertEqual(len(service_calls), 1)
        self.assertEqual(service_calls[0][1:4], (self.evidence, self.preflight, 'en'))
        self.assertEqual(service_calls[0][4], next(argv for name, argv, _ in calls if name == 'consumer-en-launch'))
        return receipt

    def test_launch_timeout_keeps_primary_failure_after_capture(self):
        failure = subprocess.TimeoutExpired(self.argv, 30)
        self.run_caller(failure)
        observed = json.loads((self.evidence / 'consumer-failure-capture/consumer-en/OBSERVATION.json').read_text())
        self.assertTrue(observed['launch_timed_out'])
        self.assertFalse(observed['runtime_authority'])

    def test_capture_failure_keeps_original_exception_and_records_failure(self):
        failure = subprocess.TimeoutExpired(self.argv, 30)
        receipt = self.run_caller(failure, RuntimeError('synthetic capture refusal'))
        self.assertEqual(receipt['consumer_failure_capture_errors'],
                         [{'language': 'en', 'error_type': 'RuntimeError',
                           'error': 'synthetic capture refusal', 'runtime_authority': False}])

    def test_capture_receipt_failure_cannot_replace_primary_failure(self):
        class UnwritableReceipt(dict):
            def setdefault(self, key, default=None):
                raise OSError('synthetic diagnostic receipt failure')
        self.run_caller(subprocess.TimeoutExpired(self.argv, 30),
                        RuntimeError('synthetic capture refusal'),
                        receipt=UnwritableReceipt(verified_runtime_observations=[]),
                        service_error=RuntimeError('synthetic service capture refusal'))

    def test_service_capture_failure_cannot_replace_original_launch_failure(self):
        failure = subprocess.TimeoutExpired(self.argv, 30)
        receipt = self.run_caller(failure, service_error=RuntimeError('synthetic service capture refusal'))
        self.assertEqual(receipt['consumer_launch_service_capture_errors'],
                         [{'language': 'en', 'error_type': 'RuntimeError',
                           'error': 'synthetic service capture refusal', 'runtime_authority': False}])

    def test_original_oracle_failure_is_captured_and_rethrown(self):
        self.run_caller(RuntimeError('synthetic original oracle refusal'), oracle_error=True)
        observed = json.loads((self.evidence / 'consumer-failure-capture/consumer-en/OBSERVATION.json').read_text())
        self.assertEqual(observed['launch_returncode'], 0)
        self.assertFalse(observed['launch_timed_out'])
        self.assertFalse(observed['runtime_authority'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
