"""Focused real closed-export and original consumer resource controls."""
import ast
import copy
from pathlib import Path
import unittest
from application_release_device_consumer import (
    read_anchor, read, validate_terminal, verify_generated, resource, HERE)

class ConsumerContinuation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.anchor = read_anchor()
        cls.terminal = read(Path(cls.anchor['export_evidence']) / 'execution.json')

    def test_actual_closed_export(self):
        validate_terminal(self.anchor, self.terminal)

    def test_different_failure_is_rejected(self):
        value = copy.deepcopy(self.terminal)
        value['error'] = 'a different failure'
        with self.assertRaises(ValueError):
            validate_terminal(self.anchor, value)

    def test_advanced_consumer_is_not_replayed(self):
        value = copy.deepcopy(self.terminal)
        value['external_consumer_build'] = 'PASS'
        with self.assertRaises(ValueError):
            validate_terminal(self.anchor, value)

    def test_wrong_export_owner_is_rejected(self):
        value = copy.deepcopy(self.terminal)
        value['resumed_from']['execution_id'] = value['run_id']
        with self.assertRaises(ValueError):
            validate_terminal(self.anchor, value)

    def test_actual_original_resource_and_exact_inverse(self):
        resource(HERE.parents[2])
        verify_generated()
        source = (HERE / 'run_application_split_release_consumer.py').read_text()
        tree = ast.parse(source)
        run = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == 'execute')
        calls = [n.func.id for n in ast.walk(run) if isinstance(n, ast.Call) and isinstance(n.func, ast.Name)]
        self.assertNotIn('export_products', calls)
        self.assertNotIn('verify_frameworks', calls)
        self.assertNotIn('collect', calls)
        self.assertIn('consumer_project', calls)
        self.assertIn('verify_ownership', calls)
        commands = [ast.get_source_segment(source, n) for n in ast.walk(run)
                    if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) and n.func.id == 'command']
        self.assertEqual(len([v for v in commands if "'external-consumer-build'" in v]), 1)
        self.assertFalse(any("'framework-build'" in v for v in commands))

if __name__ == '__main__':
    unittest.main()
