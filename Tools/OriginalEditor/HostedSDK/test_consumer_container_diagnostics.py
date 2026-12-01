"""Focused POSIX controls for pre-launch diagnostic attribution and failure custody.

The recorded query is an authentic input fixture. Producer validation, command
callbacks and temporary paths are synthetic; no Apple command is executed.
"""
import copy
from datetime import datetime
import importlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

EDITOR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(EDITOR))
from HostedSDK import consumer_container_diagnostics as diagnostic

FIXTURES = Path(__file__).with_name('container-query-review-20261201')
ACTUAL = json.loads((FIXTURES / 'ACTUAL_CONTAINER_QUERY.json').read_bytes())
PREFLIGHT = json.loads((FIXTURES / 'PREFLIGHT_SELECTED.json').read_bytes())
PRODUCER = {key: PREFLIGHT[key] for key in ('source_sha', 'run_id', 'run_attempt')}


class ContainerDiagnosticsControls(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.evidence = self.root / 'evidence'
        self.evidence.mkdir()
        self.preflight = copy.deepcopy(PREFLIGHT)
        self.udid = self.preflight['selected']['ipad']['udid']
        self.actual = copy.deepcopy(ACTUAL)
        self.actual['cwd'] = str(self.root)
        self.now = datetime.fromisoformat(ACTUAL['finished_at']).timestamp() + 0.5

        def fixture_identity(value):
            diagnostic.require(value == PRODUCER, 'Synthetic producer fixture mismatch')
        patch = mock.patch.object(diagnostic, 'validate_producer', side_effect=fixture_identity)
        patch.start()
        self.addCleanup(patch.stop)
        self.write_query('app')

    def write_query(self, kind, actual=None):
        value = copy.deepcopy(actual or self.actual)
        value['command'][-1] = kind
        label = 'actual-consumer-' + kind + '-container'
        (self.evidence / (label + '.command.json')).write_text(json.dumps(value))
        for stream in ('stdout', 'stderr'):
            (self.evidence / (label + '.' + stream + '.log')).write_bytes(b'')
        return value

    def window(self, **changes):
        values = dict(root=self.root, evidence=self.evidence, preflight=self.preflight,
                      udid=self.udid, bundle_id=diagnostic.BUNDLE_ID, kind='app',
                      actual=self.actual, now=self.now)
        values.update(changes)
        return diagnostic.container_window(**values)

    def capture(self, callback, kind='app'):
        with mock.patch.object(diagnostic.time, 'time', return_value=self.now):
            return diagnostic.capture_container_failure(
                self.root, self.evidence, self.preflight, self.udid,
                diagnostic.BUNDLE_ID, kind, callback)

    def caller(self):
        text = (EDITOR / 'run_hosted_framework_acceptance.py').read_text()
        start = text.index("    container_kind = 'app'\n")
        end = text.index('    require(Path(installed).is_dir()', start)
        block = text[start:end]
        namespace = {'Path': Path}
        exec('def call(root, evidence, preflight, udid, bundle_id, command, receipt):\n'
             + block + '    return installed, data\n', namespace)
        return namespace['call']

    def invoke(self, callback, receipt):
        return self.caller()(self.root, self.evidence, self.preflight, self.udid,
                             diagnostic.BUNDLE_ID, callback, receipt)

    def test_actual_terminal_query_window(self):
        value = self.window()
        self.assertEqual(value['query_start'], '2026-12-01 05:13:06+0000')
        self.assertEqual(value['query_end'], '2026-12-01 05:13:46+0000')
        self.assertEqual(value['original_started_at'], ACTUAL['started_at'])
        self.assertEqual(value['original_finished_at'], ACTUAL['finished_at'])
        self.assertEqual(value['producer'], PRODUCER)

    def test_data_query_has_distinct_scope(self):
        actual = self.write_query('data')
        value = self.window(kind='data', actual=actual)
        self.assertEqual(value['container_kind'], 'data')
        with self.assertRaises(RuntimeError):
            self.window(kind='data')

    def test_foreign_producer_device_and_bundle_are_rejected(self):
        variants = []
        for key in ('source_sha', 'run_id', 'run_attempt'):
            p = copy.deepcopy(self.preflight)
            p[key] = 'foreign'
            variants.append({'preflight': p})
        for key in ('udid', 'name'):
            p = copy.deepcopy(self.preflight)
            p['selected']['ipad'][key] = 'foreign'
            variants.append({'preflight': p})
        variants += [{'bundle_id': 'foreign.app'}, {'udid': 'not-a-uuid'}]
        for values in variants:
            with self.subTest(values=values):
                with self.assertRaises((RuntimeError, ValueError)):
                    self.window(**values)

    def test_exact_failed_command_and_original_deadline_are_required(self):
        variants = [
            {'command': ACTUAL['command'][:-1] + ['data']},
            {'cwd': str(self.root / 'other')}, {'timeout_seconds': 31},
            {'returncode': None}, {'returncode': True}, {'timed_out': 1},
            {'returncode': 0, 'timed_out': False},
        ]
        for changes in variants:
            with self.subTest(changes=changes):
                actual = self.actual | changes
                with self.assertRaises(RuntimeError):
                    self.window(actual=actual)

    def test_stale_future_and_inverted_windows_are_rejected(self):
        for value in (self.now + 121, self.now - 2):
            with self.assertRaises(RuntimeError):
                self.window(now=value)
        actual = self.actual | {'started_at': ACTUAL['finished_at'],
                                'finished_at': ACTUAL['started_at']}
        with self.assertRaises(RuntimeError):
            self.window(actual=actual)

    def test_changed_or_aliased_stream_is_rejected(self):
        path = self.evidence / 'actual-consumer-app-container.stdout.log'
        path.write_bytes(b'changed')
        with self.assertRaises(RuntimeError):
            self.window()
        path.unlink()
        target = self.root / 'empty'
        target.write_bytes(b'')
        path.symlink_to(target)
        with self.assertRaises(RuntimeError):
            self.window()

    def test_only_two_bounded_reads_when_first_query_fails(self):
        calls = []
        def command(argv, root, evidence, label, seconds):
            calls.append((argv, root, evidence, label, seconds))
            if len(calls) == 1:
                raise RuntimeError('synthetic host log failure')
        result = self.capture(command)
        self.assertEqual(len(calls), 2)
        self.assertEqual(calls[0][0][:2], ['log', 'show'])
        self.assertEqual(calls[1][0][:4], ['xcrun', 'simctl', 'spawn', self.udid])
        for argv, root, evidence, label, seconds in calls:
            self.assertEqual(seconds, 30)
            self.assertEqual(argv[argv.index('--start') + 1], '2026-12-01 05:13:06+0000')
            self.assertEqual(argv[argv.index('--end') + 1], '2026-12-01 05:13:46+0000')
            self.assertNotIn('launch', argv)
            self.assertNotIn('boot', argv)
            self.assertNotIn('get_app_container', argv)
        self.assertIn(self.udid, calls[0][0][-1])
        self.assertIn(diagnostic.BUNDLE_ID, calls[1][0][-1])
        self.assertEqual(result['captures'][0]['status'], 'CAPTURE_FAILED')
        self.assertFalse(result['runtime_authority'])
        self.assertFalse(result['cause_established'])

    def test_existing_diagnostic_receipt_is_not_overwritten(self):
        self.capture(lambda *args: None)
        path = self.evidence / 'actual-consumer-app-container-diagnostics.json'
        before = path.read_bytes()
        command = mock.Mock()
        with self.assertRaises(RuntimeError):
            self.capture(command)
        command.assert_not_called()
        self.assertEqual(path.read_bytes(), before)
        path.unlink()
        partial = self.evidence / 'actual-consumer-app-container-failure-host-events.command.json'
        partial.write_bytes(b'prior partial')
        with self.assertRaises(RuntimeError):
            self.capture(command)
        command.assert_not_called()
        self.assertEqual(partial.read_bytes(), b'prior partial')

    def test_original_caller_success_keeps_two_queries(self):
        calls = []
        def command(argv, root, evidence, label, seconds):
            calls.append((argv, label, seconds))
            return str(self.root / argv[-1]) + '\n'
        with mock.patch.object(diagnostic, 'capture_container_failure') as capture:
            installed, data = self.invoke(command, {})
            capture.assert_not_called()
        self.assertEqual(installed, str(self.root / 'app'))
        self.assertEqual(data, self.root / 'data')
        self.assertEqual([x[0] for x in calls],
                         [['xcrun', 'simctl', 'get_app_container', self.udid,
                           diagnostic.BUNDLE_ID, kind] for kind in ('app', 'data')])
        self.assertEqual([x[2] for x in calls], [30, 30])

    def test_original_failure_is_primary_and_prevents_next_query(self):
        for kind in ('app', 'data'):
            for diagnostic_failure in (RuntimeError('capture failed'), InterruptedError('capture interrupted')):
                with self.subTest(kind=kind, diagnostic_failure=type(diagnostic_failure).__name__):
                    calls, receipt = [], {}
                    failure = subprocess.TimeoutExpired(ACTUAL['command'][:-1] + [kind], 30)
                    def command(argv, root, evidence, label, seconds):
                        calls.append(argv[-1])
                        if argv[-1] == kind:
                            raise failure
                        return str(self.root / argv[-1])
                    with mock.patch.object(diagnostic, 'capture_container_failure',
                                           side_effect=diagnostic_failure) as capture:
                        with self.assertRaises(subprocess.TimeoutExpired) as caught:
                            self.invoke(command, receipt)
                    self.assertIs(caught.exception, failure)
                    self.assertEqual(calls, ['app'] if kind == 'app' else ['app', 'data'])
                    self.assertEqual(capture.call_args.args[-2], kind)
                    self.assertIn('consumer_container_diagnostics_error', receipt)

    def test_original_interruption_skips_diagnostics(self):
        error = InterruptedError('synthetic original interruption')
        with mock.patch.object(diagnostic, 'capture_container_failure') as capture:
            with self.assertRaises(InterruptedError) as caught:
                self.invoke(mock.Mock(side_effect=error), {})
            self.assertIs(caught.exception, error)
            capture.assert_not_called()


if __name__ == '__main__':
    unittest.main(verbosity=2)
