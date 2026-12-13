"""Portable validator controls; fabricated dictionaries are never native evidence."""
import copy
import json
import os
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
import current_focus as focus


class CurrentFocusControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scope = focus.load_scope()
        cls.originals = {}
        repository = os.environ["PINKHA_FOCUS_SOURCE_REPOSITORY"]
        def read(path):
            if path not in cls.originals:
                cls.originals[path] = subprocess.check_output(
                    ["git", "-C", repository, "show", focus.APP + ":" + path], timeout=30)
            return cls.originals[path]
        cls.read = staticmethod(read)
        cls.profile = focus.create_profile(cls.scope, read)
        cls.source = read(cls.scope["source"]["path"])
        cls.contract = focus.current_contract(cls.scope, cls.profile, cls.source)
        cls.old_source = subprocess.check_output([
            "git", "-C", repository, "show",
            cls.scope["historicalSource"]["revision"] + ":" + cls.scope["historicalSource"]["path"]], timeout=30)
        cls.udid = "00000000-0000-0000-0000-000000000001"  # Validator-only test data.

    def enumeration(self):
        return {"errors": [], "values": [{"testPlan": "AnytypeTests", "disabledTests": [],
                "enabledTests": [{"identifier": value} for value in self.contract["compiled_identifiers"]]}]}

    def results(self):
        nodes = []
        for name, row in self.scope["methods"].items():
            identifier = "AnytypeTests/TextBlockFocusLifecycleTests/" + name + "(" + "".join(
                item["name"] + ":" for item in row["parameters"]) + ")"
            node = {"nodeType": "Test Case", "nodeIdentifier": identifier, "result": "Passed", "children": []}
            if row["case_count"] > 1:
                self.assertEqual(len(row["argument_collections"]), 1)
                node["children"] = [{"nodeType": "Arguments", "name": json.dumps(value), "result": "Passed"}
                                    for value in row["argument_collections"][0]]
            nodes.append(node)
        summary = {"totalTestCount": 39, "passedTests": 39, "failedTests": 0, "skippedTests": 0,
                   "devicesAndConfigurations": [{"device": {"deviceId": self.udid, "osVersion": "27.0",
                       "osBuildNumber": "24A434", "architecture": "arm64", "platform": "iOS Simulator",
                       "modelName": "iPad validator control"}}]}
        return summary, {"children": nodes}

    def test_current_source_retains_original_declarations_and_all39_cases(self):
        old = self.profile.core.inspect_declarations(self.old_source.decode())
        self.assertEqual(len(old), 22)
        self.assertEqual(sum(row["case_count"] for row in old.values()), 34)
        self.assertTrue(all(self.scope["methods"][name] == row for name, row in old.items()))
        self.assertEqual(set(self.scope["methods"]) - set(old), {"keyboardBindingDoesNotSurviveRetiredInput"})
        self.assertEqual(len(self.contract["compiled_identifiers"]), 23)
        self.assertEqual(self.contract["declared_cases"], 39)

    def test_historical_source_cannot_be_relabelled_current(self):
        with self.assertRaises(ValueError):
            focus.current_contract(self.scope, self.profile, self.old_source)

    def test_changed_assertion_cannot_be_accepted_by_method_count(self):
        changed = self.source.replace(b"current != lifetime", b"current == lifetime", 1)
        self.assertNotEqual(changed, self.source)
        with self.assertRaises(ValueError):
            focus.current_contract(self.scope, self.profile, changed)

    def test_compiled_enumeration_rejects_omission_extra_duplicate_and_disabled(self):
        valid = self.enumeration()
        self.assertEqual(self.profile.validate_enumeration(valid, self.contract)["tests_executed"], 0)
        for mutation in ("omitted", "extra", "duplicate", "disabled"):
            with self.subTest(mutation=mutation):
                value = copy.deepcopy(valid); row = value["values"][0]
                if mutation == "omitted": row["enabledTests"].pop()
                if mutation == "extra": row["enabledTests"].append({"identifier": "AnytypeTests/Other/testExtra()"})
                if mutation == "duplicate": row["enabledTests"].append(copy.deepcopy(row["enabledTests"][0]))
                if mutation == "disabled": row["disabledTests"].append(copy.deepcopy(row["enabledTests"][0]))
                with self.assertRaises(ValueError):
                    self.profile.validate_enumeration(value, self.contract)

    def test_full_control_tree_and_missing_current_method_are_distinct(self):
        summary, tree = self.results()
        value = self.profile.validate_results(summary, tree, self.udid)
        self.assertEqual((value["actual_method_count"], value["declared_case_count"]), (23, 39))
        tree["children"] = [row for row in tree["children"]
                            if "keyboardBindingDoesNotSurviveRetiredInput" not in row["nodeIdentifier"]]
        summary.update(totalTestCount=34, passedTests=34)
        with self.assertRaises(ValueError):
            self.profile.validate_results(summary, tree, self.udid)

    def test_argument_omission_duplicate_skip_and_unknown_schema_are_rejected(self):
        for mutation in ("omitted", "duplicate", "skipped", "unknown"):
            with self.subTest(mutation=mutation):
                summary, tree = self.results()
                node = next(row for row in tree["children"] if "keyboardBindingDoesNotSurviveRetiredInput" in row["nodeIdentifier"])
                if mutation == "omitted": node["children"].pop()
                if mutation == "duplicate": node["children"][1] = copy.deepcopy(node["children"][0])
                if mutation == "skipped": node["children"][0]["result"] = "Skipped"
                if mutation == "unknown": node["children"][0]["nodeType"] = "Unreviewed"
                with self.assertRaises(ValueError):
                    self.profile.validate_results(summary, tree, self.udid)

    def test_original_ipad_device_and_zero_failure_rules_remain(self):
        for mutation in ("iphone", "foreign-device", "zero", "failure"):
            with self.subTest(mutation=mutation):
                summary, tree = self.results()
                device = summary["devicesAndConfigurations"][0]["device"]
                if mutation == "iphone": device["modelName"] = "iPhone validator control"
                if mutation == "foreign-device": device["deviceId"] = "00000000-0000-0000-0000-000000000002"
                if mutation == "zero": summary.update(totalTestCount=0, passedTests=0)
                if mutation == "failure": summary.update(passedTests=38, failedTests=1)
                with self.assertRaises(ValueError):
                    self.profile.validate_results(summary, tree, self.udid)

    def test_private_original_host_binding_cannot_silently_omit_current_method(self):
        sentinel = object(); before = sys.modules.get("focus_lifecycle_profile", sentinel)
        hooks = {"require": focus.require, "NATIVE": "AnytypeTests"}
        original = self.read(focus.HOST_PATH)
        proof = focus.bind_original_focus_hooks(hooks, original, self.profile)
        selectors = self.contract["compiled_identifiers"]
        self.assertEqual(hooks["invocation_selectors"](selectors, self.contract), ["AnytypeTests/TextBlockFocusLifecycleTests"])
        self.assertIs(hooks["host_validation_module"](self.contract, {}), self.profile)
        with self.assertRaises(ValueError):
            hooks["invocation_selectors"](selectors[:-1], self.contract)
        wrong = copy.deepcopy(self.contract); wrong["source_sha256"] = self.scope["historicalSource"]["sha256"]
        with self.assertRaises(ValueError):
            hooks["invocation_selectors"](selectors, wrong)
        self.assertIs(sys.modules.get("focus_lifecycle_profile", sentinel), before)
        self.assertFalse(proof["originalFunctionsChanged"])

    def test_changed_original_validator_is_rejected_before_loading(self):
        with self.assertRaises(ValueError):
            focus.create_profile(self.scope, lambda path: self.read(path) + b"\n")


if __name__ == "__main__":
    unittest.main()
