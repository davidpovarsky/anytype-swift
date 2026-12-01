"""Transport controls only; synthetic children never represent Xcode/SDK acceptance."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parent / 'HostedRelease'))
from HostedSDK import package_resolution_transport as policy
import release_process

FIXTURE = HERE / 'resolver-transport-proof-46556981965'
PIN = {'identity': policy.ARTIFACT['identity'], 'kind': 'remoteSourceControl',
       'location': policy.ARTIFACT['location'],
       'state': {'revision': policy.ARTIFACT['revision'], 'version': policy.ARTIFACT['version']}}
FAILURE = ("xcodebuild: error: Could not resolve package dependencies:\n  failed downloading '"
           + policy.ARTIFACT['url'] + "' which is required by binary target '"
           + policy.ARTIFACT['target'] + "': badResponseStatusCode(618)\n  fatalError\n")


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


class TransportControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)
        self.evidence = self.root / 'evidence'
        self.evidence.mkdir()
        lock = self.root / policy.LOCK
        lock.parent.mkdir(parents=True)
        lock.write_text(json.dumps({'pins': [PIN]}))
        self.argv = ['xcodebuild', '-resolvePackageDependencies', '-onlyUsePackageVersionsFromResolvedFile']
        self.calls = []

    def record(self, name, arguments, root, timeout, *, code, stderr='', timed_out=False):
        out, err = b'synthetic stdout\n', stderr.encode()
        (self.evidence / (name + '.stdout.log')).write_bytes(out)
        (self.evidence / (name + '.stderr.log')).write_bytes(err)
        row = {'command': list(map(str, arguments)), 'cwd': str(root),
               'timeout_seconds': timeout, 'returncode': code, 'timed_out': timed_out,
               'process_group': 999, 'owned_group_drained': True,
               'unexpected_children_after_parent_exit': False,
               'stdout_sha256': sha(out), 'stderr_sha256': sha(err)}
        (self.evidence / (name + '.command.json')).write_text(json.dumps(row))
        return row

    def executor(self, arguments, root, evidence, name, timeout):
        self.assertEqual(Path(evidence), self.evidence)
        self.calls.append((list(arguments), str(root), name, timeout))
        if name == policy.FIRST:
            self.record(name, arguments, root, timeout, code=74, stderr=FAILURE)
            raise RuntimeError(policy.ERROR)
        self.record(name, arguments, root, timeout, code=0)
        return 'synthetic resolved'

    def recovery(self):
        return json.loads((self.evidence / 'package-resolution-transport-recovery.json').read_bytes())

    def test_authentic_retained_failure_is_exact_and_admitted(self):
        manifest = json.loads((FIXTURE / 'MANIFEST.json').read_bytes())
        for name, row in manifest['files'].items():
            raw = (FIXTURE / name).read_bytes()
            self.assertEqual((len(raw), sha(raw)), (row['bytes'], row['sha256']))
            shutil.copyfile(FIXTURE / name, self.evidence / name)
        row = json.loads((self.evidence / (policy.FIRST + '.command.json')).read_bytes())
        result = policy.verified_transport_failure(row['command'], row['cwd'], self.evidence)
        self.assertEqual(result['original_command'], row)
        self.assertEqual(row['returncode'], 74)
        self.assertFalse(row['timed_out'])
        self.assertEqual(manifest['source'], '339c05660c4721bc1349ec1389c586e9593e09e9')
        self.assertEqual(manifest['job_id'], 142355049176)
        upstream = (FIXTURE / 'upstream-Package.swift').read_bytes()
        self.assertEqual(hashlib.sha1(b'blob ' + str(len(upstream)).encode() + b'\0' + upstream).hexdigest(),
                         'eca49219c1c0e84698ba38438de8605842bed9c1')
        self.assertIn(('url: "' + policy.ARTIFACT['url'] + '"').encode(), upstream)
        self.assertIn(('checksum: "' + policy.ARTIFACT['checksum'] + '"').encode(), upstream)

    def test_settlement_identity_and_log_tampering_are_refused(self):
        row = self.record(policy.FIRST, self.argv, self.root, 900, code=74, stderr=FAILURE)
        changes = {'returncode': 1, 'timed_out': True, 'owned_group_drained': False,
                   'unexpected_children_after_parent_exit': True, 'timeout_seconds': 901,
                   'process_group': None, 'cwd': '/foreign',
                   'command': ['xcodebuild', '-resolvePackageDependencies'],
                   'stdout_sha256': '0' * 64, 'stderr_sha256': '0' * 64}
        path = self.evidence / (policy.FIRST + '.command.json')
        for key, value in changes.items():
            with self.subTest(key=key):
                path.write_text(json.dumps({**row, key: value}))
                with self.assertRaises(RuntimeError):
                    policy.verified_transport_failure(self.argv, self.root, self.evidence)
        path.write_text(json.dumps(row))
        (self.evidence / (policy.FIRST + '.stderr.log')).write_text(FAILURE + 'tamper')
        with self.assertRaisesRegex(RuntimeError, 'evidence changed'):
            policy.verified_transport_failure(self.argv, self.root, self.evidence)

    def test_other_status_url_target_checksum_and_combined_error_are_refused(self):
        failures = [
            FAILURE.replace('(618)', '(403)'),
            FAILURE.replace('v1.3.1', 'v1.3.2'),
            FAILURE.replace('AnalyticsConnectorFramework', 'AnotherFramework'),
            FAILURE.replace(policy.ARTIFACT['url'], 'https://example.invalid/artifact.zip'),
            FAILURE.replace('badResponseStatusCode(618)', 'checksum mismatch'),
            FAILURE + '  a second resolver error\n',
            'error: an earlier independent failure\n' + FAILURE,
            FAILURE + FAILURE,
        ]
        for stderr in failures:
            with self.subTest(stderr=stderr):
                self.record(policy.FIRST, self.argv, self.root, 900, code=74, stderr=stderr)
                with self.assertRaises(RuntimeError):
                    policy.verified_transport_failure(self.argv, self.root, self.evidence)

    def test_same_command_retry_receives_only_remaining_budget(self):
        with patch.object(policy.time, 'monotonic', side_effect=[0, 260.138263, 261, 261]):
            result = policy.resolve_packages(self.argv, self.root, self.evidence, self.executor, lambda: True)
        self.assertEqual(result, 'synthetic resolved')
        self.assertEqual(self.calls, [(self.argv, str(self.root), policy.FIRST, 900),
                                     (self.argv, str(self.root), policy.RETRY, 639)])
        first = json.loads((self.evidence / (policy.FIRST + '.command.json')).read_bytes())
        self.assertEqual(first['returncode'], 74)
        self.assertEqual(self.recovery()['status'], 'SAME_ORIGINAL_COMMAND_RESOLVED_AFTER_TRANSPORT_RETRY')
        self.assertEqual(self.recovery()['total_elapsed_seconds'], 261)

    def test_budget_exhaustion_and_late_success_do_not_pass(self):
        with patch.object(policy.time, 'monotonic', side_effect=[0, 900.1, 900.2]):
            with self.assertRaisesRegex(RuntimeError, 'budget is exhausted'):
                policy.resolve_packages(self.argv, self.root, self.evidence, self.executor, lambda: True)
        self.assertEqual(len(self.calls), 1)
        self.assertEqual(self.recovery()['status'], 'FAILED')
        (self.evidence / 'package-resolution-transport-recovery.json').unlink()
        self.calls.clear()
        with patch.object(policy.time, 'monotonic', side_effect=[0, 260, 901, 901]):
            with self.assertRaisesRegex(RuntimeError, 'aggregate.*exceeded'):
                policy.resolve_packages(self.argv, self.root, self.evidence, self.executor, lambda: True)
        self.assertEqual(len(self.calls), 2)
        self.assertEqual(self.recovery()['status'], 'FAILED')

    def test_source_or_original_pin_change_prevents_retry(self):
        with self.assertRaisesRegex(RuntimeError, 'source/lock changed'):
            policy.resolve_packages(self.argv, self.root, self.evidence, self.executor, lambda: False)
        self.assertEqual(len(self.calls), 1)
        (self.evidence / 'package-resolution-transport-recovery.json').unlink()
        (self.root / policy.LOCK).write_text(json.dumps({'pins': [{**PIN, 'state': {
            'revision': '0' * 40, 'version': '1.3.1'}}]}))
        with self.assertRaisesRegex(RuntimeError, 'original AnalyticsConnector pin'):
            policy.resolve_packages(self.argv, self.root, self.evidence, self.executor, lambda: True)
        self.assertEqual(len(self.calls), 2)

    def test_second_failure_is_terminal_without_third_attempt(self):
        def fails(arguments, root, evidence, name, timeout):
            self.calls.append(name)
            self.record(name, arguments, root, timeout, code=74, stderr=FAILURE)
            raise RuntimeError('Actual Release command failed or left an undrained child: ' + name)
        with self.assertRaisesRegex(RuntimeError, policy.RETRY):
            policy.resolve_packages(self.argv, self.root, self.evidence, fails, lambda: True)
        self.assertEqual(self.calls, [policy.FIRST, policy.RETRY])
        self.assertEqual(self.recovery()['status'], 'FAILED')
        self.assertTrue((self.evidence / (policy.FIRST + '.command.json')).exists())

    def test_normal_success_unrelated_exception_and_old_recovery_are_not_retried(self):
        calls = []
        def success(*args):
            calls.append(args)
            return 'original success'
        self.assertEqual(policy.resolve_packages(self.argv, self.root, self.evidence, success, lambda: False),
                         'original success')
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0][-2:], (policy.FIRST, 900))
        def unrelated(*args):
            raise RuntimeError('unrelated failure')
        with self.assertRaisesRegex(RuntimeError, '^unrelated failure$'):
            policy.resolve_packages(self.argv, self.root, self.evidence, unrelated, lambda: True)
        prior = self.evidence / 'package-resolution-transport-recovery.json'
        prior.write_bytes(b'preserved prior evidence')
        with self.assertRaisesRegex(RuntimeError, 'fresh separate evidence'):
            policy.resolve_packages(self.argv, self.root, self.evidence, self.executor, lambda: True)
        self.assertEqual(prior.read_bytes(), b'preserved prior evidence')
        self.assertEqual(len(self.calls), 1)

    @unittest.skipUnless(hasattr(__import__('os'), 'killpg'), 'real POSIX process-group control')
    def test_real_original_process_helper_preserves_both_settled_children(self):
        child = self.root / 'synthetic-transport-child.py'
        state = self.root / 'synthetic-first-exit'
        child.write_text("from pathlib import Path\nimport sys\np=Path(sys.argv[1])\n"
                         "if not p.exists():\n p.write_text('first')\n"
                         " sys.stderr.write(" + repr(FAILURE) + ")\n sys.exit(74)\n"
                         "print('synthetic transport child complete')\n")
        argv = [sys.executable, '-B', str(child), str(state)]
        result = policy.resolve_packages(argv, self.root, self.evidence, release_process.command, lambda: True)
        self.assertEqual(result.strip(), 'synthetic transport child complete')
        for name, code in [(policy.FIRST, 74), (policy.RETRY, 0)]:
            row = json.loads((self.evidence / (name + '.command.json')).read_bytes())
            self.assertEqual(row['command'], argv)
            self.assertEqual(row['returncode'], code)
            self.assertTrue(row['owned_group_drained'])
            self.assertFalse(row['unexpected_children_after_parent_exit'])
            self.assertFalse(release_process.group_alive(row['process_group']))


if __name__ == '__main__':
    unittest.main()
