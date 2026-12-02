#!/usr/bin/env python3
"""One explicit DATA path-join test; no controller/donor imports or host action."""
import argparse
import ast
import hashlib
import io
import json
from pathlib import Path
import unittest

from test_native_start_binding import NativeStartBindingTests


def pin(path):
    body = path.read_bytes()
    return {'bytes': len(body), 'sha256': hashlib.sha256(body).hexdigest()}


class PrivateRolePathJoinTests(unittest.TestCase):
    paths = None

    def test_frozen_helper_native_writer_templates_and_relay_use_one_original_path(self):
        p = self.paths
        helper = p['privateHelper'].read_bytes()
        self.assertEqual(pin(p['privateHelper']), {
            'bytes': 15715, 'sha256': '9ff044fc5f47817e396271961042c89f8328c472f04b7aea39a62685657a5cf1'})
        helper_tree = ast.parse(helper)
        load = next(n for n in helper_tree.body if isinstance(n, ast.FunctionDef) and n.name == 'load_admission')
        role_node = next(n for n in ast.walk(load) if isinstance(n, ast.Assign) and
                         any(isinstance(t, ast.Name) and t.id == 'expected_names' for t in n.targets))
        original_names = ast.literal_eval(role_node.value)
        self.assertEqual(original_names, {'handshake': 'native-handshake.json', 'swiftResult': 'swift-result.json'})

        native = p['nativeSource'].read_bytes()
        native_tree = ast.parse(native)
        roles = next(n.value for n in native_tree.body if isinstance(n, ast.Assign) and
                     any(isinstance(t, ast.Name) and t.id == 'PRIVATE_ROLES' for t in n.targets))
        role_values = {ast.literal_eval(k): v for k, v in zip(roles.keys, roles.values)}
        expected_role = ast.parse('str(BRIDGE / ' + repr(original_names['handshake']) + ')', mode='eval').body
        self.assertEqual(ast.dump(role_values['handshake']), ast.dump(expected_role))
        environment = next(n.value for n in native_tree.body if isinstance(n, ast.Assign) and
                           any(isinstance(t, ast.Name) and t.id == 'ENVIRONMENT_BASE' for t in n.targets))
        env_values = {ast.literal_eval(k): v for k, v in zip(environment.keys, environment.values)}
        self.assertEqual(ast.dump(env_values['PINKHA_STRUCTURAL_COMPLETE_SWIFT_HANDSHAKE']),
                         ast.dump(ast.parse("PRIVATE_ROLES['handshake']", mode='eval').body))

        # Reuse only the unchanged pure fixture/AST extraction helpers, never
        # call any of the four prior test methods or a runtime controller.
        data = NativeStartBindingTests()
        data.setUp()
        expected = data.d['NATIVE_LAUNCH_EXPECTED']
        self.assertEqual(pin(p['nativeSource']), {'bytes': 43899, 'sha256': expected['runnerSHA256']})
        expected_path = expected['privateRoles']['handshake']
        self.assertEqual(Path(expected_path).name, original_names['handshake'])
        native_input = json.loads(p['nativeInputTemplate'].read_bytes())
        native_root = json.loads(p['nativeRootTemplate'].read_bytes())
        for template in (native_input, native_root):
            self.assertEqual(template['runnerSHA256'], expected['runnerSHA256'])
            self.assertEqual(template['privateRoles'], expected['privateRoles'])
            self.assertEqual(template['compiledPins'], expected['compiledPins'])
            self.assertEqual(template['command'], expected['command'])
        self.assertEqual(native_input['environment']['PINKHA_STRUCTURAL_COMPLETE_SWIFT_HANDSHAKE'], expected_path)
        self.assertEqual(native_root['state'], 'SOURCE_ONLY_NOT_ADMITTED')
        self.assertFalse(native_input['runtimeDispatchAuthorized'])
        self.assertEqual(native_input['testInvocationsAuthorized'], 0)

        start, actual, admission, raw = data.fixture()
        self.assertIsNone(data.verify(start, raw, admission))
        self.assertEqual(start['startedUTC'], '2000-01-01T00:00:00+00:00')
        for drift in ('old-basename', 'old-writer'):
            start, actual, admission, _ = data.fixture()
            if drift == 'old-basename':
                actual['privateRoles']['handshake'] = expected_path.replace('/native-handshake.json', '/handshake.json')
            else:
                actual['runnerSHA256'] = 'f33ccec6d3358f30d7fafd189e5d8200f0c1130e54098436bfde42a9e590955d'
            raw = data.bind_input(start, actual, admission)
            with self.subTest(drift=drift), self.assertRaises(data.refused):
                data.verify(start, raw, admission)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--native-source', type=Path, required=True)
    parser.add_argument('--native-input-template', type=Path, required=True)
    parser.add_argument('--native-root-template', type=Path, required=True)
    parser.add_argument('--private-helper', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    a = parser.parse_args()
    assert not a.output.exists()
    paths = {'nativeSource': a.native_source, 'nativeInputTemplate': a.native_input_template,
             'nativeRootTemplate': a.native_root_template, 'privateHelper': a.private_helper,
             'relaySource': Path(__file__).with_name('relay_darwin_one_hop.py'),
             'oldPureFixture': Path(__file__).with_name('test_native_start_binding.py')}
    before = {k: pin(p) for k, p in paths.items()}
    PrivateRolePathJoinTests.paths = paths
    name = 'test_frozen_helper_native_writer_templates_and_relay_use_one_original_path'
    out = io.StringIO()
    result = unittest.TextTestRunner(stream=out, verbosity=2).run(
        unittest.TestSuite([PrivateRolePathJoinTests(name)]))
    assert before == {k: pin(p) for k, p in paths.items()}
    record = {'contract': 'pro02-paired-private-role-path-data-result-v1',
              'state': 'PASS_PURE_DATA_ONLY' if result.wasSuccessful() else 'FAIL_RETAINED',
              'newMethods': [name], 'methodCount': result.testsRun,
              'failureCount': len(result.failures), 'errorCount': len(result.errors),
              'skipCount': len(result.skipped), 'inputs': before, 'sourceUnchanged': True,
              'oldFiveRouteTestsRerun': 0, 'priorFourLaunchTestsRerun': 0,
              'runtimeControllerImports': 0, 'frozenDonorImports': 0,
              'runtimeSubprocesses': 0, 'MacActions': 0, 'SSHInvocations': 0,
              'log': out.getvalue(), 'runtimeQualified': False,
              'scope': 'One frozen-helper/native-path/template/relay DATA join; two rehashed semantic drift negatives. Expired synthetic copies cannot admit any runtime.'}
    with a.output.open('x') as f:
        json.dump(record, f, indent=2, sort_keys=True)
        f.write('\n')
    print(json.dumps(record, sort_keys=True))
    return 0 if result.wasSuccessful() and result.testsRun == 1 and not result.skipped else 1


if __name__ == '__main__':
    raise SystemExit(main())
