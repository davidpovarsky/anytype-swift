#!/usr/bin/env python3
"""Four start-binding DATA controls, never a native receipt or runtime admission.

Only selected pure definitions are evaluated. Synthetic receipts are expired,
use nonexistent local copy paths and cannot pass the real file/Window admission.
No controller/donor import, subprocess, SSH, port, native or Swift invocation.
"""
import ast
import copy
from datetime import datetime, timedelta
import hashlib
import json
from pathlib import Path
import re
import unittest


def definitions():
    path = Path(__file__).with_name('relay_darwin_one_hop.py')
    source = path.read_bytes()
    tree = ast.parse(source, filename=str(path))
    functions = {'Refused', 'require', 'sha', 'json_value', 'verify_native_launch'}
    constants = {'NATIVE_LAUNCH_EXPECTED', 'NATIVE_INPUT_PATH', 'NATIVE_GATE_PATH', 'MAX_META'}
    nodes = [n for n in tree.body if
             isinstance(n, (ast.FunctionDef, ast.ClassDef)) and n.name in functions or
             isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id in constants
                                               for t in n.targets)]
    assert {n.name for n in nodes if isinstance(n, (ast.FunctionDef, ast.ClassDef))} == functions
    assert {t.id for n in nodes if isinstance(n, ast.Assign) for t in n.targets} == constants
    namespace = {'datetime': datetime, 'timedelta': timedelta,
                 'hashlib': hashlib, 'json': json, 're': re}
    exec(compile(ast.Module(body=nodes, type_ignores=[]), str(path), 'exec'), namespace)
    return namespace


class NativeStartBindingTests(unittest.TestCase):
    def setUp(self):
        self.d = definitions()
        self.refused = self.d['Refused']

    @staticmethod
    def encode(value):
        return (json.dumps(value, sort_keys=True) + '\n').encode()

    def bind_input(self, start, actual, admission):
        raw = self.encode(actual)
        pin = {'path': '/synthetic-only/no-runtime/copied-native-input.json',
               'bytes': len(raw), 'sha256': hashlib.sha256(raw).hexdigest()}
        admission['nativeInput'] = pin
        start['input'] = dict(pin, path=self.d['NATIVE_INPUT_PATH'])
        return raw

    def fixture(self):
        actual = copy.deepcopy(self.d['NATIVE_LAUNCH_EXPECTED'])
        actual.update(sourceBefore={'syntheticOnly': True}, processes=[], sameSelectorGuard={},
                      privateInputFenceBefore={'syntheticOnly': True}, resourcesBefore={})
        actual['gateInput'] = {'path': self.d['NATIVE_GATE_PATH'], 'bytes': 23, 'sha256': 'a' * 64}
        actual['environment'] = {'PINKHA_STRUCTURAL_COMPLETE_SWIFT_GATE_INPUT_SHA256': 'a' * 64}
        pins = actual['compiledPins']
        admission = {
            'nativeInput': None,
            'nativeStart': {'path': '/synthetic-only/no-runtime/copied-native-start.json'},
            'nativeBinary': {'path': actual['command'][0], 'bytes': pins['binaryBytes'],
                             'sha256': pins['binary']},
            'nativeCompileQualification': {'sha256': pins['rootCompileReview']},
            'nativeGateInputSHA256': 'a' * 64,
            'nativeDeadlineUTC': '2000-01-01T00:06:00+00:00',
            'deadlineUTC': '2000-01-01T00:05:00+00:00',
        }
        start = {
            'pid': 12345, 'uid': 1000, 'state': 'S', 'ppid': 12344,
            'processGroup': 12345, 'sessionID': 12345, 'startTicks': 987654,
            'startedUTC': '2000-01-01T00:00:00+00:00', 'input': None,
            'binarySHA256': pins['binary'], 'nativeDeadlineUTC': admission['nativeDeadlineUTC'],
            'nativeDeadlineKind': 'conservative-process-launch-bound',
            'nativeContextStartObserved': False, 'nativeContextSeconds': 360,
        }
        raw = self.bind_input(start, actual, admission)
        return start, actual, admission, raw

    def verify(self, start, raw, admission):
        return self.d['verify_native_launch'](self.encode(start), raw, admission)

    def test_exact_original_shape_allows_local_copy_paths_and_earlier_effective_end(self):
        start, actual, admission, raw = self.fixture()
        before = copy.deepcopy((start, actual, admission))
        self.assertNotEqual(admission['nativeInput']['path'], start['input']['path'])
        self.assertIsNone(self.verify(start, raw, admission))
        self.assertEqual((start, actual, admission), before)
        admission['deadlineUTC'] = start['nativeDeadlineUTC']
        self.assertIsNone(self.verify(start, raw, admission))
        # This is only a pure DATA join, not an unexpired Window or file admission.
        self.assertEqual(start['startedUTC'], '2000-01-01T00:00:00+00:00')
        self.assertFalse(start['nativeContextStartObserved'])

    def test_closed_start_identity_and_original_full_input_copy_are_required(self):
        changes = [
            ('extra-contract', lambda s, a: s.update(contract='invented-start-contract')),
            ('missing-state', lambda s, a: s.pop('state')),
            ('pid-bool', lambda s, a: s.update(pid=True)),
            ('pid-zero', lambda s, a: s.update(pid=0)),
            ('parent-zero', lambda s, a: s.update(ppid=0)),
            ('ticks-zero', lambda s, a: s.update(startTicks=0)),
            ('foreign-uid', lambda s, a: s.update(uid=501)),
            ('foreign-group', lambda s, a: s.update(processGroup=12346)),
            ('foreign-session', lambda s, a: s.update(sessionID=12346)),
            ('state-empty', lambda s, a: s.update(state='')),
            ('observed-context-invention', lambda s, a: s.update(nativeContextStartObserved=True)),
            ('kind-invention', lambda s, a: s.update(nativeDeadlineKind='actual-context-start')),
            ('context-float', lambda s, a: s.update(nativeContextSeconds=360.0)),
            ('local-origin-substitution', lambda s, a: s['input'].update(path=a['nativeInput']['path'])),
            ('origin-extra', lambda s, a: s['input'].update(contract='invented')),
            ('input-size-drift', lambda s, a: s['input'].update(bytes=s['input']['bytes'] + 1)),
            ('input-hash-drift', lambda s, a: s['input'].update(sha256='b' * 64)),
            ('copy-hash-drift', lambda s, a: a['nativeInput'].update(sha256='b' * 64)),
            ('start-binary-drift', lambda s, a: s.update(binarySHA256='b' * 64)),
        ]
        for label, change in changes:
            start, _, admission, raw = self.fixture()
            change(start, admission)
            with self.subTest(label=label), self.assertRaises(self.refused):
                self.verify(start, raw, admission)
        start, _, admission, raw = self.fixture()
        with self.assertRaises(self.refused):
            self.verify(start, raw + b' ', admission)

    def test_actual_input_source_runner_compile_selector_and_gate_provenance_is_exact(self):
        changes = [
            ('preparation-contract', lambda i: i.update(contract='pro02-complete-paired-native-runtime-preparation-v1')),
            ('source', lambda i: i.update(sourceCommit='0' * 40)),
            ('tree', lambda i: i.update(sourceTree='0' * 40)),
            ('runner', lambda i: i.update(runnerSHA256='0' * 64)),
            ('selector', lambda i: i.update(nativeSelector='OtherTest')),
            ('command', lambda i: i['command'].append('-test.run=OtherTest')),
            ('cwd', lambda i: i.update(cwd='/foreign-native')),
            ('compile', lambda i: i['compiledPins'].update(compileInput='0' * 64)),
            ('compile-type', lambda i: i['compiledPins'].update(binaryBytes=float(i['compiledPins']['binaryBytes']))),
            ('limits', lambda i: i['deadlineLimits'].update(nativeContextSeconds=361)),
            ('roles', lambda i: i['privateRoles'].update(handshake='/foreign/handshake.json')),
            ('not-dispatched', lambda i: i.update(runtimeDispatchAuthorized=False)),
            ('count-bool', lambda i: i.update(testInvocationsAuthorized=True)),
            ('second-invocation', lambda i: i.update(testInvocationsAuthorized=2)),
            ('recompile', lambda i: i.update(recompileAuthorized=True)),
            ('service-mutation', lambda i: i.update(serviceMutationAuthorized=True)),
            ('retry', lambda i: i.update(automaticRetry=True)),
            ('real-data', lambda i: i.update(realUserData=True)),
            ('preflight-absent', lambda i: i.pop('sourceBefore')),
            ('gate-origin', lambda i: i['gateInput'].update(path='/foreign/shared-gate-input.json')),
            ('gate-digest', lambda i: i['gateInput'].update(sha256='0' * 64)),
            ('gate-bytes', lambda i: i['gateInput'].update(bytes=0)),
            ('gate-environment', lambda i: i['environment'].update(PINKHA_STRUCTURAL_COMPLETE_SWIFT_GATE_INPUT_SHA256='0' * 64)),
        ]
        for label, change in changes:
            start, actual, admission, _ = self.fixture()
            change(actual)
            # Rebind the full synthetic input hash, so each case reaches the
            # changed semantic join instead of merely failing the byte pin.
            raw = self.bind_input(start, actual, admission)
            with self.subTest(label=label), self.assertRaises(self.refused):
                self.verify(start, raw, admission)
        for key in ('nativeBinary', 'nativeCompileQualification'):
            start, _, admission, raw = self.fixture()
            admission[key]['sha256'] = '0' * 64
            with self.subTest(admission=key), self.assertRaises(self.refused):
                self.verify(start, raw, admission)

    def test_deadline_is_the_original_aware_utc_launch_bound_without_refresh(self):
        cases = [
            ('recorded-extension', lambda s, a: (s.update(nativeDeadlineUTC='2000-01-01T00:06:01+00:00'), a.update(nativeDeadlineUTC='2000-01-01T00:06:01+00:00'))),
            ('refreshed-scalar', lambda s, a: a.update(nativeDeadlineUTC='2000-01-01T00:07:00+00:00')),
            ('effective-extension', lambda s, a: a.update(deadlineUTC='2000-01-01T00:06:01+00:00')),
            ('launch-naive', lambda s, a: s.update(startedUTC='2000-01-01T00:00:00')),
            ('launch-non-utc', lambda s, a: s.update(startedUTC='2000-01-01T01:00:00+01:00')),
            ('recorded-naive', lambda s, a: s.update(nativeDeadlineUTC='2000-01-01T00:06:00')),
            ('effective-naive', lambda s, a: a.update(deadlineUTC='2000-01-01T00:05:00')),
            ('invalid-date', lambda s, a: s.update(startedUTC='not-a-date')),
        ]
        for label, change in cases:
            start, _, admission, raw = self.fixture()
            change(start, admission)
            with self.subTest(label=label), self.assertRaises(self.refused):
                self.verify(start, raw, admission)


if __name__ == '__main__':
    unittest.main()
