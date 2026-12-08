"""Focused original Device02 custody controls; no producer/native invocation."""
import ast
import copy
import json
from pathlib import Path
import unittest
from application_release_device_postbuild import (
    read_anchor, read, validate_terminal, verify_generated, SOURCE, COMPILED_CONTROL)

class DevicePostbuildCustody(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.anchor = read_anchor()
        old = Path(cls.anchor['original_evidence'])
        cls.base = [cls.anchor, read(old / 'execution.json'),
                    read(old / 'source-before.json'), read(old / 'source-after.json'),
                    read(old / 'framework-build.command.json'), read(old / 'release-execution.json')]

    def test_actual_closed_compiler_receipts(self):
        validate_terminal(*self.base)

    def test_wrong_terminal_boundary(self):
        values = copy.deepcopy(self.base)
        values[1]['error'] = 'a different native failure'
        with self.assertRaises(ValueError):
            validate_terminal(*values)

    def test_wrong_source_owner(self):
        values = copy.deepcopy(self.base)
        values[2]['head_sha'] = '0' * 40
        with self.assertRaises(ValueError):
            validate_terminal(*values)

    def test_wrong_compiler_controller(self):
        values = copy.deepcopy(self.base)
        values[1]['control_sha'] = SOURCE
        with self.assertRaises(ValueError):
            validate_terminal(*values)

    def test_nonterminal_or_unsuccessful_compiler(self):
        values = copy.deepcopy(self.base)
        values[4]['returncode'] = 1
        with self.assertRaises(ValueError):
            validate_terminal(*values)

    def test_advanced_consumer_not_replayed(self):
        values = copy.deepcopy(self.base)
        values[1]['external_consumer_build'] = 'PASS'
        with self.assertRaises(ValueError):
            validate_terminal(*values)

    def test_all_other_original_gates_unchanged(self):
        verify_generated()
        path = Path(__file__).with_name('run_application_split_release_postbuild.py')
        source = path.read_text()
        tree = ast.parse(source)
        run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'execute')
        calls = [ast.get_source_segment(source, n) for n in ast.walk(run)
                 if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'command']
        self.assertEqual(len([x for x in calls if "'external-consumer-build'" in x]), 1)
        self.assertFalse(any("'framework-build'" in x for x in calls))
        self.assertTrue(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                            and n.func.id == 'verify_ownership' for n in ast.walk(run)))
        self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Name)
                             and n.func.id in {'collect', 'resolve_packages'} for n in ast.walk(run)))

if __name__ == '__main__':
    unittest.main()
