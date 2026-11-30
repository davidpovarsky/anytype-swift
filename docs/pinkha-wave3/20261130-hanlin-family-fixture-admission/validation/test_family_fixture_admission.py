#!/usr/bin/env python3
"""New-only offline qualification of the exact compiled-family source successor.

Loads the reviewed Python controls and their immutable input table. No compiler,
Git process, network request, installation, or accepted older test is executed.
The synthetic Owner returns fixed source evidence solely to exercise head_scope;
it never represents a current runner or product acceptance.
"""
import copy
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
FIXTURE = "Packages/HanlinPlatform/Tests/HanlinScriptExtensionsTests/HanlinScriptWidgetExecutionLifetimeTests.swift"
PARENT = "aa992d9685af97c45ab15891eed3f6ea3d17293a"
PARENT_TREE = "de81f1ca3f00653607129fdce34175b1f85f4275"
CHILD = "f" * 40
CHILD_TREE = "e" * 40


def read_input(pin):
    path = Path(pin["path"])
    before = path.lstat()
    if not stat.S_ISREG(before.st_mode) or path.is_symlink() or before.st_nlink != 1:
        raise AssertionError("Private regular input required")
    raw = path.read_bytes()
    after = path.lstat()
    if (before.st_dev, before.st_ino, before.st_mode, before.st_size, before.st_mtime_ns,
            before.st_ctime_ns) != (after.st_dev, after.st_ino, after.st_mode, after.st_size,
            after.st_mtime_ns, after.st_ctime_ns):
        raise AssertionError("Input changed during read")
    identity = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
        "gitBlob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
    if identity != {key: pin[key] for key in identity}:
        raise AssertionError("Whole input identity differs")
    return raw


def load_module(path, name):
    spec = importlib.util.spec_from_file_location(name, path)
    result = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(result)
    return result


class FamilyFixtureAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        plan = json.loads(Path(os.environ["HANLIN_FAMILY_VALIDATION_INPUT"]).read_text())
        if set(plan["inputs"]) != {"controller", "helper", "spec", "fixtureBefore", "fixtureAfter"}:
            raise AssertionError("Closed five-input role set required")
        cls.plan = plan
        cls.raw = {role: read_input(pin) for role, pin in plan["inputs"].items()}
        cls.value = json.loads(cls.raw["spec"])
        cls.helper = load_module(plan["inputs"]["helper"]["path"], "family_fixture_helper")
        cls.controller = load_module(plan["inputs"]["controller"]["path"], "family_fixture_controller")
        if cls.value["ready"] is not False:
            raise AssertionError("Only the inactive reviewed source table is used offline")

    def current_source(self):
        previous = copy.deepcopy(self.value["preparationEvidenceReuse"]["fixtureFamilyCorrection"]["source"])
        return {**previous, "commit": CHILD, "tree": CHILD_TREE,
                "parent": PARENT, "familyPredecessor": previous}

    def test_exact_family_successor_admission_and_refusals(self):
        c, value = self.controller, self.value
        graph = {}
        chain = [
            (CHILD, CHILD_TREE), (PARENT, PARENT_TREE),
            (c.FAILED_FIXTURE_STARTUP, c.FAILED_FIXTURE_STARTUP_TREE),
            (c.FAILED_CURRENT_ADMISSION, c.FAILED_CURRENT_ADMISSION_TREE),
            (c.FAILED_LIFETIME, c.FAILED_LIFETIME_TREE),
            (c.FAILED_SDK_ADMISSION, c.FAILED_SDK_ADMISSION_TREE),
            (c.FAILED_REGRESSION, c.FAILED_REGRESSION_TREE),
            (c.FAILED_PREPARATION, c.FAILED_PREPARATION_TREE),
            (c.SCHEMA_ROUTE, c.SCHEMA_ROUTE_TREE),
            (c.PREVIOUS_ROUTE, c.PREVIOUS_ROUTE_TREE),
            (value["sourceBaseCommit"], value["sourceBaseTree"]),
        ]
        for index, (commit, tree) in enumerate(chain):
            graph[commit] = {"tree": tree, "parents": [chain[index + 1][0]] if index + 1 < len(chain) else value["sourceBaseParents"]}
        graph[c.CURRENT_LIFETIME] = {"tree": c.CURRENT_LIFETIME_TREE, "parents": [value["shippingCommit"]]}
        graph[c.PR23] = {"tree": value["pr23Tree"], "parents": []}
        graph[value["shippingCommit"]] = {"tree": value["shippingTree"], "parents": value["shippingParents"]}

        def resolve(expression):
            match = re.fullmatch(r"HEAD((?:\^[12])*)(\^\{tree\})?", expression)
            if match is None:
                raise AssertionError("Unexpected original Git operand")
            commit = CHILD
            for number in re.findall(r"\^([12])", match[1]):
                commit = graph[commit]["parents"][int(number) - 1]
            return graph[commit]["tree"] if match[2] else commit

        outputs = {
            "composition-exact-delta": [row["status"] + "\t" + row["path"] for row in value["changedPaths"]],
            "composition-exact-preparation-child": [
                "M\t.github/workflows/validate-app-split.yml",
                "M\tScripts/ProductSplit/sdk_mini_composition.py",
                "M\tScripts/ProductSplit/sdk_mini_composition_inputs.json",
                "A\tScripts/Runtime/current_preparation_reuse.py",
                "A\tScripts/Runtime/Tests/test_current_preparation_reuse.py",
                "M\tScripts/ProductSplit/export_cross_app_simulator.py"],
            "composition-exact-system-compiler-child": [
                "M\t.github/workflows/validate-app-split.yml",
                "M\tScripts/ProductSplit/sdk_mini_composition.py",
                "M\tScripts/ProductSplit/sdk_mini_composition_inputs.json",
                "M\tScripts/Runtime/current_preparation_reuse.py",
                "A\tScripts/Runtime/Tests/test_system_compiler_admission.py"],
            "composition-exact-family-fixture-child": [
                "M\t.github/workflows/validate-app-split.yml",
                "M\tScripts/ProductSplit/sdk_mini_composition.py",
                "M\tScripts/ProductSplit/sdk_mini_composition_inputs.json",
                "M\tScripts/Runtime/current_preparation_reuse.py", "M\t" + FIXTURE],
            "composition-initial-status": [],
        }
        calls = []
        class Result:
            def __init__(self, lines):
                self.lines = lines
            def read_text(self):
                return "\n".join(self.lines) + ("\n" if self.lines else "")
        class Owner:
            def run(self, argv, label, timeout):
                calls.append((argv, label, timeout))
                if label == "composition-source-identities":
                    if argv[:2] != ["git", "rev-parse"] or len(argv[2:]) != 30:
                        raise AssertionError("Exactly 30 original ancestry operands required")
                    return Result([resolve(item) for item in argv[2:]])
                if label == "composition-exact-family-fixture-child":
                    if argv != ["git", "diff", "--no-renames", "--name-status", PARENT, CHILD]:
                        raise AssertionError("Only the direct aa992 child is selected")
                return Result(outputs[label])
        with patch.dict(os.environ, {"GITHUB_SHA": CHILD}):
            observed = c.head_scope(None, value, Owner())
        self.assertEqual(observed, self.current_source())
        self.assertEqual(len(calls), 6)
        self.assertEqual([item[1] for item in calls], [
            "composition-source-identities", "composition-exact-delta",
            "composition-exact-preparation-child", "composition-exact-system-compiler-child",
            "composition-exact-family-fixture-child", "composition-initial-status"])
        self.assertTrue(all(item[2] == 30 for item in calls))

        # These are the real successor predicates, with no artifact/installer entry.
        snapshot = copy.deepcopy(value)
        self.helper.join_family_preparation_source(observed, value["preparationEvidenceReuse"]["source"],
                                                  value, CHILD)
        selection = self.helper.fixture_source_selection(value)
        self.assertEqual((selection["files"], selection["unchangedRepositoryRows"],
                          selection["changedRepositoryRows"]), (1025, 1024, 1))
        self.assertEqual(selection["changedPath"], FIXTURE)
        self.assertEqual(selection["compiledFamily"], "systemLarge")
        self.assertEqual(selection["before"]["gitBlob"], "452f09f4218ca93ac9ae171ff63a94fb7506f56b")
        self.assertEqual(selection["previousSelected"]["gitBlob"], "e9f4db13c30d165bd6d7dfe37e7ff4594586d9ff")
        self.assertEqual(selection["after"]["gitBlob"], "7f0dfe0752bd86acb5286c75bcfd3df2cb2e2b06")
        self.assertEqual(selection["productionAndResourceDifferences"], [])
        self.assertIs(selection["full1025EqualityClaimed"], False)
        self.assertEqual(value, snapshot)
        wrong_family = copy.deepcopy(value)
        wrong_family["preparationEvidenceReuse"]["fixtureFamilyCorrection"]["fixture"]["compiledFamily"] = "systemMedium"
        with self.assertRaises(ValueError):
            self.helper.fixture_source_selection(wrong_family)
        second_change = copy.deepcopy(value)
        next(row for row in second_change["sharedSourceRows"] if row["path"] != FIXTURE)["gitBlob"] = "0" * 40
        with self.assertRaises(ValueError):
            self.helper.fixture_source_selection(second_change)
        wrong_parent = copy.deepcopy(observed)
        wrong_parent["parent"] = c.FAILED_FIXTURE_STARTUP
        with self.assertRaises(ValueError):
            self.helper.join_family_preparation_source(wrong_parent,
                value["preparationEvidenceReuse"]["source"], value, CHILD)
        wrong_beforeimage = copy.deepcopy(observed)
        wrong_beforeimage["familyPredecessor"]["tree"] = "0" * 40
        with self.assertRaises(ValueError):
            self.helper.join_family_preparation_source(wrong_beforeimage,
                value["preparationEvidenceReuse"]["source"], value, CHILD)
        before, after = self.raw["fixtureBefore"], self.raw["fixtureAfter"]
        marker = b'@Suite("Current ScriptWidget preparation lifetime", .serialized)'
        self.assertEqual(before[before.index(marker):], after[after.index(marker):])
        text = after.decode("utf-8")
        self.assertEqual(re.findall(r"@Test\s+func\s+([A-Za-z_]\w*)\(", text),
                         value["lifetimePackage"]["methods"])
        self.assertEqual(text.count('family: "systemLarge"'), 2)
        self.assertNotIn('family: "systemMedium"', text)
        self.assertEqual(text.count("guard program.families.contains(widget.family) else {"), 1)
        self.assertLess(text.index("guard program.families.contains(widget.family) else {"),
                        text.index("try store.publish"))


if __name__ == "__main__":
    unittest.main()
