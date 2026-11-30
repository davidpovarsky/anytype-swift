"""No network: private transport uniqueness, immutable identity and safe errors."""
import ast
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock

import hosted_private_transport as transport


ROOT = Path(__file__).resolve().parents[3]


class PrivateAssetNameControls(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.path = Path(temporary.name) / 'explicit-control.json'
        self.path.write_bytes(b'{"qualification":false}\n')

    def test_case_only_and_exact_duplicates_refuse_before_post(self):
        for existing in ('fresh-QUALIFICATION.json', 'fresh-qualification.json'):
            with self.subTest(existing=existing), mock.patch.object(transport, 'private_release',
                    return_value={'assets': [{'name': existing}]}), mock.patch.object(transport.subprocess, 'run') as post:
                with self.assertRaisesRegex(RuntimeError, 'already exists'):
                    transport.upload(self.path, 'fresh-qualification.json')
                post.assert_not_called()

    def test_success_preserves_state_size_digest_and_readback(self):
        value = {'id': 123, 'name': 'fresh-qualification.json', 'state': 'uploaded',
                 'size': self.path.stat().st_size, 'digest': 'sha256:' + transport.sha(self.path)}
        result = subprocess.CompletedProcess([], 0, json.dumps(value).encode(), b'')
        with mock.patch.object(transport, 'private_release', return_value={'assets': []}), \
                mock.patch.object(transport.subprocess, 'run', return_value=result), \
                mock.patch.object(transport, 'asset_present', return_value=value) as readback:
            self.assertEqual(transport.upload(self.path, value['name']), value)
            readback.assert_called_once_with(value)

    def test_upload_response_cannot_change_immutable_bytes_or_state(self):
        good = {'id': 123, 'name': 'fresh-qualification.json', 'state': 'uploaded',
                'size': self.path.stat().st_size, 'digest': 'sha256:' + transport.sha(self.path)}
        for field, bad in (('state', 'starter'), ('size', 0), ('digest', 'sha256:' + '0' * 64)):
            with self.subTest(field=field):
                value = dict(good)
                value[field] = bad
                result = subprocess.CompletedProcess([], 0, json.dumps(value).encode(), b'')
                with mock.patch.object(transport, 'private_release', return_value={'assets': []}), \
                        mock.patch.object(transport.subprocess, 'run', return_value=result), \
                        mock.patch.object(transport, 'asset_present') as readback:
                    with self.assertRaisesRegex(RuntimeError, 'digest or byte count'):
                        transport.upload(self.path, value['name'])
                    readback.assert_not_called()

    def test_error_reports_only_bounded_status_and_allowlisted_enums(self):
        secret = 'artificial-sensitive-value/DO-NOT-PRINT'
        body = {'message': secret, 'url': secret, 'errors': [
            {'resource': 'ReleaseAsset', 'code': 'already_exists', 'field': 'name', 'value': secret},
            {'resource': secret, 'code': secret, 'field': secret},
            {'resource': 'ghp_AlphanumericSecretMarker', 'code': 'ghp_AlphanumericSecretMarker',
             'field': 'ghp_AlphanumericSecretMarker'}]}
        result = subprocess.CompletedProcess([], 1, json.dumps(body).encode(),
                                             ('gh: ' + secret + ' (HTTP 422)').encode())
        detail = transport.upload_error_metadata(result)
        self.assertEqual(detail, {'returncode': 1, 'http_status': 422,
                                 'errors': [{'resource': 'ReleaseAsset', 'code': 'already_exists', 'field': 'name'}]})
        self.assertNotIn(secret, json.dumps(detail))
        self.assertNotIn('ghp_AlphanumericSecretMarker', json.dumps(detail))
        huge = subprocess.CompletedProcess([], 1, b'x' * 16385, b'')
        self.assertEqual(transport.upload_error_metadata(huge),
                         {'returncode': 1, 'body_omitted_over_bytes': 16384})
        nested = subprocess.CompletedProcess([], 1, b'[' * 2000 + b']' * 2000, b'')
        self.assertEqual(transport.upload_error_metadata(nested), {'returncode': 1})

    def test_debug_and_release_terminal_names_cannot_collide_with_packet_roles(self):
        roles = {'framework_archive', 'framework_distribution', 'qualification', 'original_source',
                 'hanlin_source', 'source_before', 'source_after', 'public_host_contract',
                 'production_input', 'release_execution', 'debug_producer_context',
                 'debug_qualification', 'native_adoption'}
        terminal = ['controller-RESULT.json', 'execution.json', 'QUALIFICATION.json']
        for file in ('hosted_sdk_job.py', 'hosted_release_job.py'):
            path = ROOT / 'Tools/OriginalEditor' / file
            tree = ast.parse(path.read_text())
            calls = [node for node in ast.walk(tree) if isinstance(node, ast.Call)
                     and isinstance(node.func, ast.Attribute) and node.func.attr == 'append'
                     and isinstance(node.func.value, ast.Name) and node.func.value.id == 'terminal']
            self.assertEqual(len(calls), 1)
            upload = calls[0].args[0]
            self.assertIsInstance(upload, ast.Call)
            self.assertEqual(upload.func.id, 'upload')
            expression = ast.Expression(upload.args[1])
            names = [eval(compile(expression, str(path), 'eval'), {}, {'prefix': 'explicit-control', 'name': name})
                     for name in terminal]
            names.extend('explicit-control-' + role + ('.zip' if role == 'framework_archive' else '.json')
                         for role in roles)
            names.extend('explicit-control-' + suffix for suffix in ('FINAL.json', 'PACKET.json', 'RETENTION.json'))
            self.assertEqual(len(names), len({name.casefold() for name in names}))


if __name__ == '__main__':
    unittest.main()
