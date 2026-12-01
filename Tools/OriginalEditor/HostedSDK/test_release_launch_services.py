"""Focused source controls for owned Release service diagnostics, not Apple runs."""
import copy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch
import uuid

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'HostedRelease'))
import release_launch_services as services


class ReleaseLaunchServicesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.evidence = Path(self.temp.name).resolve()
        self.root = self.evidence / 'source'
        self.root.mkdir()
        self.udid = str(uuid.uuid4()).upper()
        self.preflight = {'status': 'PREFLIGHT_PASS_UI_NOT_RUN', 'source_sha': 'a' * 40,
                          'run_id': '12345', 'run_attempt': '1',
                          'selected': {'ipad': {'udid': self.udid,
                                       'name': 'OriginalEditor-Release-12345-ipad'}}}
        destination = self.evidence / 'consumer-failure-capture/consumer-en'
        self.launch = ['xcrun', 'simctl', 'launch',
                       '--stdout=' + str(destination / 'application.stdout.log'),
                       '--stderr=' + str(destination / 'application.stderr.log'),
                       '--terminate-running-process', self.udid, services.BUNDLE_ID,
                       '--original-editor-nonce', str(uuid.uuid4()).upper(),
                       '-AppleLanguages', '(en)', '-AppleLocale', 'en_US']
        self.now = time.time()
        stamp = lambda value: datetime.fromtimestamp(value, timezone.utc).isoformat()
        self.actual = {'command': self.launch, 'cwd': str(self.root), 'returncode': -15,
                       'timed_out': True, 'timeout_seconds': 30, 'owned_group_drained': True,
                       'started_at': stamp(self.now - 31.25), 'finished_at': stamp(self.now - 0.25)}
        self.addCleanup(patch.stopall)
        patch.dict(os.environ, {'GITHUB_SHA': 'a' * 40, 'GITHUB_RUN_ID': '12345',
                               'GITHUB_RUN_ATTEMPT': '1'}).start()
        self.assertFalse(os.environ.get('OTZARIA_LOCAL_EXECUTION'))

    def capture(self, command):
        (self.evidence / 'consumer-en-launch.command.json').write_text(json.dumps(self.actual))
        with patch.object(services.time, 'time', return_value=self.now):
            return services.capture_launch_service_events(
                self.root, self.evidence, self.preflight, 'en', self.launch, command)

    def test_exact_owned_time_scopes_have_only_two_bounded_read_only_queries(self):
        calls = []
        result = self.capture(lambda *args: calls.append(args))
        self.assertEqual(len(calls), 2)
        self.assertEqual([args[4] for args in calls], [30, 30])
        self.assertEqual(calls[0][0][:2], ['log', 'show'])
        self.assertEqual(calls[1][0][:6],
                         ['xcrun', 'simctl', 'spawn', self.udid, 'log', 'show'])
        start = datetime.fromisoformat(self.actual['started_at']).timestamp()
        end = datetime.fromisoformat(self.actual['finished_at']).timestamp()
        for argv, root, evidence, label, _ in calls:
            self.assertEqual((root, evidence), (self.root, self.evidence))
            self.assertIn(label, ['consumer-en-failure-host-events',
                                  'consumer-en-failure-device-launch-events'])
            self.assertNotIn('--last', argv)
            self.assertNotIn('launch', argv)
            self.assertNotIn('boot', argv)
            self.assertNotIn('erase', argv)
            self.assertNotIn('reset', argv)
            actual_start = datetime.strptime(argv[argv.index('--start') + 1],
                                             '%Y-%m-%d %H:%M:%S%z').timestamp()
            actual_end = datetime.strptime(argv[argv.index('--end') + 1],
                                           '%Y-%m-%d %H:%M:%S%z').timestamp()
            self.assertTrue(0 <= start - actual_start < 1)
            self.assertTrue(0 <= actual_end - end < 1)
        self.assertEqual(calls[0][0][-1],
                         '(subsystem BEGINSWITH "com.apple.CoreSimulator") AND eventMessage CONTAINS "' + self.udid + '"')
        predicate = calls[1][0][-1]
        self.assertIn('eventMessage CONTAINS "' + services.BUNDLE_ID + '"', predicate)
        self.assertIn('eventMessage CONTAINS "' + services.EXECUTABLE + '"', predicate)
        self.assertIn('process == "runningboardd"', predicate)
        self.assertFalse(result['runtime_authority'])
        self.assertFalse(result['cause_established'])
        self.assertEqual(result['window']['producer']['source_sha'], 'a' * 40)

    def test_foreign_or_unbounded_attempt_refuses_before_any_service_query(self):
        mutations = {
            'foreign source': lambda p, a: p.update(source_sha='b' * 40),
            'foreign owner': lambda p, a: p['selected']['ipad'].update(name='OriginalEditor-Release-999-ipad'),
            'foreign command': lambda p, a: a.update(command=self.launch[:-1] + ['foreign']),
            'not terminal': lambda p, a: a.update(returncode=None),
            'undrained': lambda p, a: a.update(owned_group_drained=False),
            'different timeout': lambda p, a: a.update(timeout_seconds=31),
            'stale': lambda p, a: a.update(started_at=datetime.fromtimestamp(self.now - 200, timezone.utc).isoformat(),
                                         finished_at=datetime.fromtimestamp(self.now - 150, timezone.utc).isoformat()),
            'unbounded': lambda p, a: a.update(started_at=datetime.fromtimestamp(self.now - 150, timezone.utc).isoformat()),
        }
        original_p, original_a = copy.deepcopy(self.preflight), copy.deepcopy(self.actual)
        for name, mutate in mutations.items():
            with self.subTest(name=name):
                self.preflight, self.actual = copy.deepcopy(original_p), copy.deepcopy(original_a)
                mutate(self.preflight, self.actual)
                calls = []
                with self.assertRaises(RuntimeError):
                    self.capture(lambda *args: calls.append(args))
                self.assertEqual(calls, [])
                self.assertFalse((self.evidence / 'consumer-en-launch-service-diagnostics.json').exists())

    def test_first_query_failure_is_retained_without_hiding_second_scope(self):
        calls = []
        def command(*args):
            calls.append(args)
            if len(calls) == 1:
                raise RuntimeError('synthetic host query refusal')
        result = self.capture(command)
        self.assertEqual(len(calls), 2)
        self.assertEqual([row['status'] for row in result['captures']],
                         ['CAPTURE_FAILED', 'CAPTURED_NOT_CAUSE_OR_ACCEPTANCE'])
        self.assertEqual(result['captures'][0]['error'], 'synthetic host query refusal')
        retained = json.loads((self.evidence / 'consumer-en-launch-service-diagnostics.json').read_text())
        self.assertEqual(retained, result)
        self.assertFalse(result['runtime_authority'])

    def test_successful_original_launch_does_not_trigger_service_queries(self):
        self.actual.update(returncode=0, timed_out=False)
        calls = []
        result = self.capture(lambda *args: calls.append(args))
        self.assertEqual(calls, [])
        self.assertEqual(result['status'], 'NOT_CAPTURED_ORIGINAL_LAUNCH_COMPLETED')
        self.assertFalse(result['runtime_authority'])


if __name__ == '__main__':
    unittest.main(verbosity=2)
