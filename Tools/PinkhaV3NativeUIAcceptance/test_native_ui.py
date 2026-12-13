#!/usr/bin/env python3
"""Portable admission controls. These are not Apple build/UI acceptance."""
from pathlib import Path
import copy
import importlib.util
import os
import plistlib
import re
import subprocess
import tempfile
import types
import unittest
from unittest.mock import patch
import native_ui as native
current = native.current

APP_SOURCE = "e4554f355bd062902f730e4f0b230305b7902f1d"


def original_bytes(name):
    local = os.environ.get("PINKHA_NATIVE_UI_TEST_INPUTS")
    if local:
        value = (Path(local) / name).read_bytes()
    else:
        root = os.environ.get("PINKHA_NATIVE_UI_SOURCE_ROOT", str(Path(__file__).resolve().parents[2]))
        value = subprocess.check_output(["git", "-C", root, "show", APP_SOURCE + ":" + name],
                                       env=dict(os.environ, GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0"))
    expected = {**native.SOURCE_PINS, **native.ORIGINAL_PINS}[name]
    current.require(current.sha(value) == expected, "portable control input is not original: " + name)
    return value


class NativeAdmissionControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.projection = types.ModuleType("original_projection")
        exec(compile(original_bytes("Tools/AnyEnginePort/native_ui_transition_project.py"),
                     "original_projection", "exec"), cls.projection.__dict__)
        cls.historical = Path(native.__file__).with_name("original-native-project.pbxproj").read_bytes()
        cls.project, cls.scheme = (original_bytes(name) for name in native.INPUTS[:2])
        cls.ns = dict(Path=Path, copy=copy, plistlib=plistlib, TARGET=native.TARGET, require=current.require,
                      host=types.SimpleNamespace(require=current.require))
        for name, declaration in (("Tools/PinkhaDualEngineRuntime/run_prebuilt_native_ui.py", "bind"),
                                  ("Tools/AnyEnginePort/native_ui_transition_contract.py", "enumerated_identifiers"),
                                  ("Tools/AnyEnginePort/verify_native_test_execution.py", "test_cases")):
            current.extract(original_bytes(name).decode(), [declaration], cls.ns, name)

    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)

    def projection_result(self, **changes):
        args = dict(historical=self.historical, current_project=self.project, scheme=self.scheme)
        args.update(changes)
        return native.project_projection(self.projection, **args)

    def test_original_projection_has_only_native_ui_target(self):
        project, scheme, proof = self.projection_result()
        self.assertEqual(proof["selectedObjects"], 18)
        self.assertTrue(proof["selectedObjectsAfterOriginalRemovalEqual"])
        self.assertEqual(project.count(b"isa = PBXNativeTarget;"), 1)
        self.assertNotIn(b"com.apple.product-type.application", project)
        self.assertNotIn(b"XCLocalSwiftPackageReference", project)
        self.assertIn(b'buildImplicitDependencies="NO"', scheme)
        self.assertEqual(self.projection.PROJECT_SHA, native.HISTORICAL_PROJECT["sha256"])

    def test_current_projection_rejects_unreviewed_project(self):
        with self.assertRaises(ValueError):
            self.projection_result(current_project=self.project.replace(b"SWIFT_VERSION = 6.0", b"SWIFT_VERSION = 5.0"))

    def test_historical_projection_cannot_be_rewritten(self):
        with self.assertRaises(ValueError):
            self.projection_result(historical=self.historical + b"\n")

    def test_original_scheme_cannot_gain_implicit_dependencies(self):
        with self.assertRaises(ValueError):
            self.projection_result(scheme=self.scheme + b"\n")

    def test_all_original_native_methods_and_history_remain_in_source(self):
        launch, history = (original_bytes(name).decode() for name in native.INPUTS[2:])
        names = re.findall(r"\bfunc (test\w+)\(", launch)
        self.assertEqual(len(names), 28)
        self.assertEqual(len(set(names)), 28)
        self.assertEqual(len(re.findall(r"\bfunc (test\w+)\(", history)), 1)
        self.assertIn('environment["PINKHA_NATIVE_UI_UNIFIED_HOST"] != "1"', launch)
        for selector in native.SELECTORS.values():
            self.assertIn(selector.split("/")[1], names)

    def template(self):
        return {native.TARGET: {"IsUITestBundle": True, "UseUITargetAppProvidedByTests": True,
                               "DependentProductPaths": ["__TESTROOT__/Debug-iphonesimulator/Runner.app"],
                               "EnvironmentVariables": {}, "TestBundlePath": "__TESTROOT__/Original.xctest"},
                "__xctestrun_metadata__": {"FormatVersion": 1}}

    def bind(self, value=None, bundle="io.anytype.app"):
        app = self.root / "Anytype.app"
        app.mkdir(exist_ok=True)
        (app / "Info.plist").write_bytes(plistlib.dumps({"CFBundleIdentifier": bundle}))
        return self.ns["bind"](value or self.template(), self.root, app,
                               native.SELECTORS["hanlin-consent"], self.root)

    def test_original_binder_preserves_template_and_binds_one_selector(self):
        value = self.template()
        before = copy.deepcopy(value)
        configured, proof = self.bind(value)
        self.assertEqual(value, before)
        self.assertTrue(proof["exactOriginalInverse"])
        self.assertEqual(configured[native.TARGET]["OnlyTestIdentifiers"], [native.SELECTORS["hanlin-consent"]])
        self.assertEqual(configured[native.TARGET]["EnvironmentVariables"],
                         {"PINKHA_NATIVE_UI_UNIFIED_HOST": "1", "PINKHA_SIMULATOR_UI_DISPOSABLE": "1"})

    def test_original_binder_rejects_skipped_methods(self):
        value = self.template(); value[native.TARGET]["SkipTestIdentifiers"] = ["AnyTest"]
        with self.assertRaises(ValueError): self.bind(value)

    def test_original_binder_rejects_preselected_methods(self):
        value = self.template(); value[native.TARGET]["OnlyTestIdentifiers"] = ["AnyTest"]
        with self.assertRaises(ValueError): self.bind(value)

    def test_original_binder_rejects_other_application(self):
        with self.assertRaises(ValueError): self.bind(bundle="io.pinkha.anynative.dev")

    def test_original_binder_rejects_second_target(self):
        value = self.template(); value["OtherUITests"] = {}
        with self.assertRaises(ValueError): self.bind(value)

    def test_original_enumerator_rejects_empty_or_duplicate_selection(self):
        identifier = native.TARGET + "/" + native.SELECTORS["hanlin-consent"] + "()"
        for names in ([], [identifier, identifier]):
            payload = {"errors": [], "values": [{"testPlan": "Observed", "enabledTests": [{"identifier": n} for n in names], "disabledTests": []}]}
            with self.assertRaises(ValueError): self.ns["enumerated_identifiers"](payload)

    def summary(self):
        return {"totalTestCount": 1, "passedTests": 1, "failedTests": 0, "skippedTests": 0,
                "devicesAndConfigurations": [{"device": {"deviceId": "OWNED-UUID", "architecture": "arm64",
                    "platform": "iOS Simulator", "osVersion": current.OS_VERSION, "osBuildNumber": current.OS_BUILD}}]}

    def tree(self, selector=None):
        return {"children": [{"nodeType": "Test Case", "nodeIdentifier": (selector or native.SELECTORS["hanlin-consent"]) + "()", "result": "Passed"}]}

    def qualify(self, summary=None, tree=None):
        return native.qualify_result(summary or self.summary(), tree or self.tree(),
                                     native.SELECTORS["hanlin-consent"], "OWNED-UUID", self.ns["test_cases"])

    def test_one_exact_original_result_is_qualified(self):
        self.assertEqual(self.qualify()["counts"]["passedTests"], 1)

    def test_skipped_result_cannot_pass(self):
        summary = self.summary(); summary.update(passedTests=0, skippedTests=1)
        with self.assertRaises(ValueError): self.qualify(summary=summary)

    def test_result_cannot_be_another_method(self):
        with self.assertRaises(ValueError): self.qualify(tree=self.tree("NativeLaunchTests/testOther"))

    def test_result_cannot_duplicate_original_case(self):
        tree = self.tree(); tree["children"] *= 2
        with self.assertRaises(ValueError): self.qualify(tree=tree)

    def test_result_cannot_come_from_another_device(self):
        summary = self.summary(); summary["devicesAndConfigurations"][0]["device"]["deviceId"] = "OTHER"
        with self.assertRaises(ValueError): self.qualify(summary=summary)

    def test_result_cannot_come_from_another_runtime_or_platform(self):
        for key, value in (("platform", "iOS"), ("osVersion", "26.0"), ("osBuildNumber", "OTHER")):
            with self.subTest(key=key):
                summary = self.summary(); summary["devicesAndConfigurations"][0]["device"][key] = value
                with self.assertRaises(ValueError): self.qualify(summary=summary)

    def producer(self):
        process = {"source": "a" * 40, "pid": 123, "pgid": 123, "command": [
            "xcodebuild", "build-for-testing", "-project", "/tmp/Native.xcodeproj", "-scheme", "PinkhaAnyNativeTransitionUI",
            "-configuration", "Debug", "-destination", "generic/platform=iOS Simulator", "-derivedDataPath", "/tmp/DerivedData",
            "-resultBundlePath", "/tmp/UI.xcresult", "-jobs", "2", "ARCHS=arm64", "ONLY_ACTIVE_ARCH=YES",
            "ENABLE_TESTABILITY=YES", "SWIFT_OPTIMIZATION_LEVEL=-Onone", "CODE_SIGN_IDENTITY=-", "CODE_SIGNING_ALLOWED=YES",
            "CODE_SIGNING_REQUIRED=YES", "PROVISIONING_PROFILE_SPECIFIER="]}
        result = {"source": "a" * 40, "status": "PASS_NATIVE_UI_BUILD_ONLY", "exit": 0, "stopReason": None,
                  "headUnchanged": True, "trackedClean": True, "groupObservations": [[], []], "sourceInventoryMatched": True,
                  "appExists": True, "appBuilds": 0, "nativeLibraryBuilds": 0, "uiBuilds": 1, "acceptance": "NOT_RUN",
                  "xctestrun": ["/tmp/Native.xctestrun"]}
        return process, result

    def test_failed_producer_cannot_be_admitted(self):
        process, result = self.producer(); result["exit"] = 65
        with self.assertRaises(ValueError): native.validate_ui_terminal(process, result, "a" * 40)

    def test_original_native_producer_shape_is_admitted(self):
        process, result = self.producer()
        self.assertEqual(native.validate_ui_terminal(process, result, "a" * 40)["derivedData"], "/tmp/DerivedData")

    def test_native_producer_cannot_build_application(self):
        process, result = self.producer(); result["appBuilds"] = 1
        with self.assertRaises(ValueError): native.validate_ui_terminal(process, result, "a" * 40)

    def test_native_producer_must_release_owned_processes(self):
        process, result = self.producer(); result["groupObservations"] = [[{"pid": 123}], []]
        with self.assertRaises(ValueError): native.validate_ui_terminal(process, result, "a" * 40)

    def test_native_producer_cannot_change_original_configuration(self):
        process, result = self.producer(); process["command"][process["command"].index("Debug")] = "Release"
        with self.assertRaises(ValueError): native.validate_ui_terminal(process, result, "a" * 40)

    def test_native_producer_cannot_inject_extra_settings(self):
        process, result = self.producer(); process["command"].append("DISABLE_DIAMOND_PROBLEM_DIAGNOSTIC=YES")
        with self.assertRaises(ValueError): native.validate_ui_terminal(process, result, "a" * 40)

    def test_fixture_budget_retires_identity_without_reacquisition(self):
        fixture, config_path = self.root / "fixture.py", self.root / "private-config.json"
        fixture.write_bytes(b"original fixture control input\n")
        config = {"runID": "run", "pid": 567}
        witness = {"schemaVersion": 1, "runID": "run", "pid": 567, "configPath": str(config_path),
                   "entrypointPath": str(fixture), "entrypointSHA256": current.digest(fixture),
                   "processBirth": "Sun Dec 13 15:00:00 2026"}
        current.write(config_path.parent / "child-process.json", witness)
        commands = types.SimpleNamespace(capacity=lambda: None, groups=[], absent_groups=set())
        alive = types.SimpleNamespace(returncode=0, stdout="Sun Dec 13 15:00:00 2026 10 567\n")
        absent = types.SimpleNamespace(returncode=1, stdout="")
        with patch.object(current.subprocess, "run", side_effect=[alive, absent, alive]) as observe, patch.object(current, "owned_rss", return_value=0):
            native.attach_fixture_budget(commands, config_path, config, fixture, 1024 * 1024)
            with self.assertRaises(ValueError): commands.capacity()
            with self.assertRaises(ValueError): commands.capacity()
            self.assertEqual(observe.call_count, 2)


class NativeCatalogSuccessorControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = original_bytes(native.INPUTS[2])
        cls.candidate = (Path(native.__file__).resolve().parents[2] / native.INPUTS[2]).read_bytes()

    def test_catalog_successor_preserves_all_original_methods_and_fixtures(self):
        value = native.qualify_native_source(self.original, self.candidate)
        self.assertEqual(value["originalMethodBodiesUnchanged"], 28)
        self.assertEqual(value["additionalMethods"], 3)
        self.assertEqual(value["priorNativeMethodBodiesUnchanged"], 29)
        self.assertEqual(value["priorCatalogSourceSHA256"], native.CATALOG_SOURCE_SHA256)
        self.assertTrue(value["originalFixturesAndAssertionsUnchanged"])
        self.assertEqual(value["activeStripAcceptance"], "TWO_ADDITIONAL_SCOPES_NOT_RUN")
        self.assertEqual(set(native.reviewed_selectors()), set(native.SELECTORS) | {"hanlin-original-settings"} | set(native.ACTIVITY_STAGES))

    def test_original_fixture_or_test_body_mutation_is_rejected_independently_of_pin(self):
        changed = self.candidate.replace(b'XCTAssertEqual(blocks.count, 2)', b'XCTAssertEqual(blocks.count, 1)', 1)
        self.assertNotEqual(changed, self.candidate)
        with patch.object(native, "CANDIDATE_LAUNCH_SHA256", current.sha(changed)):
            with self.assertRaises(ValueError): native.qualify_native_source(self.original, changed)

    def test_unreviewed_original_catalog_helper_is_rejected(self):
        changed = self.candidate.replace(b'key.tap(); key.typeText(fixture.providerKey)', b'key.tap()', 1)
        self.assertNotEqual(changed, self.candidate)
        with self.assertRaises(ValueError): native.qualify_native_source(self.original, changed)

    def test_duplicate_added_scope_is_rejected_even_if_pin_is_changed(self):
        start = self.candidate.index(b'    // BEGIN_HANLIN_ORIGINAL_SETTINGS_UI_V3')
        end = self.candidate.index(b'    // END_HANLIN_ORIGINAL_SETTINGS_UI_V3', start)
        changed = self.candidate + self.candidate[start:end]
        with patch.object(native, "CANDIDATE_LAUNCH_SHA256", current.sha(changed)):
            with self.assertRaises(ValueError): native.qualify_native_source(self.original, changed)

    def test_prior_settings_scope_cannot_be_weakened_by_an_activity_pin(self):
        changed = self.candidate.replace(b'XCTAssertEqual(models.count, 1,', b'XCTAssertEqual(models.count, 0,', 1)
        self.assertNotEqual(changed, self.candidate)
        with patch.object(native, "CANDIDATE_LAUNCH_SHA256", current.sha(changed)):
            with self.assertRaises(ValueError): native.qualify_native_source(self.original, changed)


class NativeActivityInvocationControls(unittest.TestCase):
    def commands(self, failure=False):
        calls = []
        commands = types.SimpleNamespace(environment={"DEVELOPER_DIR": "/actual/compiler"})
        def run(argv, label, timeout, **options):
            calls.append({"argv": argv, "environment": dict(commands.environment), "options": options})
            if failure: raise RuntimeError("controlled provider command failure")
            return "captured", {"exitCode": 0}
        commands.run = run
        return commands, calls

    def test_activity_source_context_is_provider_only_and_removed_after_command(self):
        commands, calls = self.commands()
        native.run_fixture_command(commands, Path("/actual/source"), "hanlin-local-activity-completion",
                                   ["start"], "start-owned", 90)
        self.assertEqual(calls[0]["environment"][native.ACTIVITY_SOURCE_ENV],
                         "/actual/source/" + native.PROVIDER_SOURCE_ROOT)
        self.assertEqual(Path(calls[0]["argv"][2]).name, "activity_fixture.py")
        self.assertNotIn(native.ACTIVITY_SOURCE_ENV, commands.environment)
        self.assertEqual(commands.environment, {"DEVELOPER_DIR": "/actual/compiler"})

    def test_activity_source_context_is_removed_after_failure(self):
        commands, calls = self.commands(failure=True)
        with self.assertRaises(RuntimeError):
            native.run_fixture_command(commands, Path("/actual/source"), "hanlin-local-activity-cancel",
                                       ["stop"], "stop-owned", 60, capacity=False)
        self.assertEqual(calls[0]["options"], {"capacity": False})
        self.assertNotIn(native.ACTIVITY_SOURCE_ENV, commands.environment)

    def test_existing_fixture_cannot_silently_gain_timing_context(self):
        commands, calls = self.commands()
        native.run_fixture_command(commands, Path("/actual/source"), "hanlin-selected-context",
                                   ["verify"], "verify-original", 60)
        self.assertEqual(calls[0]["argv"][2], "/actual/source/" + native.PROVIDER_SOURCE_ROOT + "/fixture.py")
        self.assertNotIn(native.ACTIVITY_SOURCE_ENV, calls[0]["environment"])
        commands.environment[native.ACTIVITY_SOURCE_ENV] = "/unexpected/context"
        with self.assertRaises(ValueError):
            native.run_fixture_command(commands, Path("/actual/source"), "hanlin-selected-context",
                                       ["verify"], "verify-original", 60)
        self.assertEqual(len(calls), 1)

    def test_settings_stage_cannot_start_a_provider(self):
        commands, calls = self.commands()
        with self.assertRaises(ValueError):
            native.run_fixture_command(commands, Path("/actual/source"), "hanlin-original-settings",
                                       ["start"], "start-owned", 90)
        self.assertFalse(calls)


if __name__ == "__main__":
    unittest.main(verbosity=2)
