#!/usr/bin/env python3
"""Portable negative controls; generated objects below are not native receipts."""
from pathlib import Path
import copy
import os
import unittest
import verify_ownership as gate


class OwnershipControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scope = gate.load_map()
        root = Path(os.environ.get("PINKHA_OWNERSHIP_ORIGINAL_INPUTS", Path(__file__).resolve().parents[2]))
        cls.read = staticmethod(lambda name: (root / name).read_bytes())
        cls.apis = gate.original_apis(cls.scope, cls.read)

    def setUp(self):
        self.udid = "12345678-1234-1234-1234-123456789ABC"
        self.summary = {"totalTestCount": 16, "passedTests": 16, "failedTests": 0, "skippedTests": 0,
                        "devicesAndConfigurations": [{"device": {"deviceId": self.udid, **self.scope["runtime"]}}]}
        self.identifiers = [self.scope["target"] + "/" + self.scope["testClass"] + "/" + name + "()"
                            for name in self.scope["methods"]]
        self.tree = {"children": [{"nodeType": "Test Case", "nodeIdentifier": name, "result": "Passed"}
                                  for name in self.identifiers]}
        self.enumeration = {"errors": [], "values": [{"testPlan": "original-package-selection",
            "enabledTests": [{"identifier": name} for name in self.identifiers], "disabledTests": []}]}

    def qualify(self):
        return gate.qualify_cases(self.apis, self.scope, self.summary, self.tree, self.enumeration, self.udid)

    def test_exact_original_named_scope_is_recognized(self):
        proof = self.qualify()
        self.assertEqual(proof["counts"]["passedTests"], 16)
        self.assertEqual(len(proof["observedRequiredMethods"]), 16)
        self.assertEqual(len(proof["compiledEnabled"]), 16)

    def test_missing_extra_boolean_or_skipped_counts_are_rejected(self):
        for key, value in (("totalTestCount", 15), ("totalTestCount", 17),
                           ("passedTests", True), ("skippedTests", 1), ("failedTests", 1)):
            with self.subTest(key=key, value=value):
                old = self.summary[key]
                self.summary[key] = value
                with self.assertRaises(RuntimeError):
                    self.qualify()
                self.summary[key] = old

    def test_duplicate_or_failed_actual_cases_are_rejected(self):
        self.tree["children"].append(copy.deepcopy(self.tree["children"][0]))
        with self.assertRaises(RuntimeError):
            self.qualify()
        self.tree["children"].pop()
        self.tree["children"][0]["result"] = "Skipped"
        with self.assertRaises(RuntimeError):
            self.qualify()

    def test_foreign_or_wrong_actual_method_cannot_match(self):
        old = self.tree["children"][0]["nodeIdentifier"]
        for name in (old.replace(self.scope["target"], "ForeignTarget"), old + "/unexpected", old.replace("testChangingEditor", "testOther")):
            self.tree["children"][0]["nodeIdentifier"] = name
            with self.assertRaises(RuntimeError):
                self.qualify()

    def test_runtime_platform_architecture_and_owned_device_are_exact(self):
        device = self.summary["devicesAndConfigurations"][0]["device"]
        for key, value in (("platform", "macOS"), ("osVersion", "27.1"), ("osBuildNumber", "other"),
                           ("architecture", "x86_64"), ("deviceId", "87654321-1234-1234-1234-123456789ABC")):
            with self.subTest(key=key):
                old = device[key]
                device[key] = value
                with self.assertRaises(RuntimeError):
                    self.qualify()
                device[key] = old

    def test_one_actual_device_is_required(self):
        self.summary["devicesAndConfigurations"].append(copy.deepcopy(self.summary["devicesAndConfigurations"][0]))
        with self.assertRaises(RuntimeError):
            self.qualify()

    def test_partial_or_extra_compiled_selection_is_rejected(self):
        entries = self.enumeration["values"][0]["enabledTests"]
        last = entries.pop()
        with self.assertRaises(RuntimeError):
            self.qualify()
        entries.append(last)
        entries.append({"identifier": "PinkhaAnyHanlinTests/Other/testOther()"})
        with self.assertRaises(RuntimeError):
            self.qualify()

    def test_original_enumerator_rejects_duplicate_disabled_or_error_cases(self):
        value = self.enumeration["values"][0]
        value["enabledTests"].append(copy.deepcopy(value["enabledTests"][0]))
        with self.assertRaises(ValueError):
            self.qualify()
        value["enabledTests"].pop()
        value["disabledTests"].append(copy.deepcopy(value["enabledTests"][0]))
        with self.assertRaises(ValueError):
            self.qualify()
        value["disabledTests"].clear()
        self.enumeration["errors"] = ["original enumeration failed"]
        with self.assertRaises(ValueError):
            self.qualify()

    def test_mutated_original_helper_is_rejected_before_execution(self):
        for path in (gate.RESULT_READER, gate.ENUM_READER):
            with self.subTest(path=path), self.assertRaises(RuntimeError):
                gate.original_apis(self.scope, lambda name: self.read(name) + (b"\n" if name == path else b""))


if __name__ == "__main__":
    unittest.main(verbosity=2)
