"""Actual signal exception controls using synthetic command responses, without native execution."""
import argparse
import hashlib
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest


parser = argparse.ArgumentParser(add_help=False)
parser.add_argument('--helper', type=Path, required=True)
parser.add_argument('--evidence', type=Path, required=True)
ARGS, UNITTEST_ARGS = parser.parse_known_args()


class ConsumerCancellation(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='sdk-owned-cancellation-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.evidence = self.root / 'evidence'
        self.evidence.mkdir()
        self.app = self.root / 'OriginalEditorConsumer.app'
        self.app.mkdir()
        (self.app / 'Info.plist').write_bytes(b'synthetic command-control fixture; no SDK credit')
        self.udid = '12345678-1234-1234-1234-123456789ABC'
        spec = importlib.util.spec_from_file_location('owned_consumer_control', ARGS.helper)
        self.helper = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.helper)
        self.calls = []
        self.interruption = InterruptedError('actual original driver signal exception type')
        self.original_failure = RuntimeError('synthetic original command failure')

    def invoke(self, operation, command):
        if operation == 'install':
            return self.helper.install_signed_consumer(self.root, self.evidence, self.app, self.udid, command)
        return self.helper.boot_owned_consumer_simulator(self.root, self.evidence, self.udid, command)

    def assert_immediate(self, operation, interrupted_label, expected_labels, *, fail_first=False):
        primary = 'install-external-consumer' if operation == 'install' else 'boot-owned-simulator'

        def command(argv, root, evidence, label, timeout):
            self.calls.append(label)
            if label == interrupted_label:
                raise self.interruption
            if fail_first and label == primary:
                raise self.original_failure
            return ''

        with self.assertRaises(InterruptedError) as caught:
            self.invoke(operation, command)
        self.assertIs(caught.exception, self.interruption)
        self.assertEqual(self.calls, expected_labels)

    def test_install_signal_starts_no_diagnostic(self):
        self.assert_immediate('install', 'install-external-consumer', ['install-external-consumer'])

    def test_install_diagnostic_signal_starts_no_next_command(self):
        self.assert_immediate('install', 'install-failure-device-state',
                              ['install-external-consumer', 'install-failure-device-state'], fail_first=True)

    def test_boot_signal_starts_no_diagnostic(self):
        self.assert_immediate('boot', 'boot-owned-simulator', ['boot-owned-simulator'])

    def test_bootstatus_signal_starts_no_diagnostic(self):
        self.assert_immediate('boot', 'boot-status', ['boot-owned-simulator', 'boot-status'])

    def test_boot_diagnostic_signal_starts_no_next_command(self):
        self.assert_immediate('boot', 'boot-failure-device-state',
                              ['boot-owned-simulator', 'boot-failure-device-state'], fail_first=True)

    def receipt_interruption(self, operation):
        primary = 'install-external-consumer' if operation == 'install' else 'boot-owned-simulator'
        original_write = self.helper.write

        def write(path, value):
            if value['status'] == 'FAIL':
                raise self.interruption
            original_write(path, value)

        self.helper.write = write

        def command(argv, root, evidence, label, timeout):
            self.calls.append(label)
            if label == primary:
                raise self.original_failure
            return ''

        with self.assertRaises(InterruptedError) as caught:
            self.invoke(operation, command)
        self.assertIs(caught.exception, self.interruption)
        self.assertEqual(len(self.calls), 4)

    def test_install_failure_receipt_preserves_signal(self):
        self.receipt_interruption('install')

    def test_boot_failure_receipt_preserves_signal(self):
        self.receipt_interruption('boot')


if __name__ == '__main__':
    program = unittest.main(argv=[__file__, *UNITTEST_ARGS], verbosity=2, exit=False)
    result = {'schema': 'otzaria.synthetic-current-consumer-cancellation-controls/1',
              'status': 'PASS' if program.result.wasSuccessful() else 'FAIL',
              'helper_sha256': hashlib.sha256(ARGS.helper.read_bytes()).hexdigest(),
              'test_sha256': hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
              'tests_run': program.result.testsRun, 'failures': len(program.result.failures),
              'errors': len(program.result.errors), 'skipped': len(program.result.skipped),
              'commands_are_synthetic': True, 'native_commands': 0, 'network_requests': 0,
              'sdk_acceptance': False}
    ARGS.evidence.parent.mkdir(parents=True, exist_ok=True)
    with ARGS.evidence.open('x', encoding='utf-8', newline='\n') as stream:
        stream.write(json.dumps(result, sort_keys=True, indent=2) + '\n')
    print(json.dumps(result, sort_keys=True))
    raise SystemExit(0 if program.result.wasSuccessful() else 1)
