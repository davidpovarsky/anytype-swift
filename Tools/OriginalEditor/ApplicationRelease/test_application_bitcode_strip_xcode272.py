#!/usr/bin/env python3
"""Focused actual Apple identity and negative successor guards; no native build."""
import copy
import importlib.util
import json
import os
from pathlib import Path
import unittest
from unittest.mock import patch

import application_bitcode_strip_xcode272 as tool_gate

ROOT = Path('/Users/m1/builds/otz-sdk-successor-475cf768/source')
HERE = Path(__file__).resolve().parent
POLICY = tool_gate.read_policy()
PACKAGING = json.loads((HERE / 'application-native-device-exports.json').read_bytes())['profiles']['libssh2.framework']['device_packaging']
TOOL = Path(POLICY['actual_tool']['path'])
IDENTITY = {key: POLICY['actual_tool'][key] for key in ('bytes', 'sha256')}


def no_command(*args):
    raise AssertionError('A rejected tool must not invoke another command')


class BitcodeSuccessorControls(unittest.TestCase):
    def test_actual_signed_current_tool(self):
        from release_process import command
        evidence = Path(os.environ['OTZ_TOOL_CONTROLS_EVIDENCE'])
        proof = tool_gate.validate_tool_identity(ROOT, TOOL, IDENTITY, PACKAGING, evidence, command)
        self.assertTrue(proof['apple_requirement_verified'])
        self.assertTrue(proof['original_input_and_output_pins_unchanged'])
        self.assertFalse(proof['new_native_acceptance'])

    def test_original_historical_identity_retains_original_route(self):
        self.assertIsNone(tool_gate.validate_tool_identity(
            ROOT, TOOL, PACKAGING['apple_bitcode_strip'], PACKAGING, Path('/unused'), no_command))

    def test_wrong_current_tool_digest_rejected_before_commands(self):
        for key, value in [('bytes', 214689), ('sha256', '0' * 64)]:
            identity = {**IDENTITY, key: value}
            with self.subTest(key=key), self.assertRaises(ValueError):
                tool_gate.validate_tool_identity(ROOT, TOOL, identity, PACKAGING, Path('/unused'), no_command)

    def test_same_digest_cannot_select_a_different_tool_path(self):
        with self.assertRaises(ValueError):
            tool_gate.validate_tool_identity(ROOT, Path('/tmp/bitcode_strip'), IDENTITY,
                                             PACKAGING, Path('/unused'), no_command)

    def test_other_developer_directory_rejected_before_commands(self):
        with patch.dict(os.environ, DEVELOPER_DIR='/Applications/Xcode.app/Contents/Developer'):
            with self.assertRaises(ValueError):
                tool_gate.validate_tool_identity(ROOT, TOOL, IDENTITY, PACKAGING, Path('/unused'), no_command)

    def test_original_input_and_output_cannot_be_relaxed(self):
        for field in ('original_arm64', 'stripped_arm64', 'apple_bitcode_strip'):
            changed = copy.deepcopy(PACKAGING)
            changed[field]['sha256'] = '0' * 64
            with self.subTest(field=field), self.assertRaises(ValueError):
                tool_gate.validate_tool_identity(ROOT, TOOL, IDENTITY, changed, Path('/unused'), no_command)

    def test_original_semantic_verifier_remains_required(self):
        with self.assertRaises(ValueError):
            tool_gate.validate_tool_identity(HERE, TOOL, IDENTITY, PACKAGING, Path('/unused'), no_command)


if __name__ == '__main__':
    unittest.main(verbosity=2)
