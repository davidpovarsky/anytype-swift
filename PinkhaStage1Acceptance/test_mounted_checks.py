"""Offline controls. No Apple command is executed."""
import hashlib
import json
import os
from pathlib import Path
import plistlib
import runpy
from types import SimpleNamespace
import tempfile
import unittest
from unittest.mock import patch
import uuid

import run_mounted_checks as launcher
from test_mounted_contract import sample
from test_ui_build import synthetic_products


class MountedChecks(unittest.TestCase):
    def setUp(self):
        root = Path(self.enterContext(tempfile.TemporaryDirectory()))
        self.page = sample()[0]
        self.args = SimpleNamespace(check="passage", disposable_simulator=uuid.uuid4(),
                                    fixture=root / "page.json", xctestrun=synthetic_products(root)[0])
        self.args.fixture.write_text(json.dumps(self.page))
        self.udid = str(self.args.disposable_simulator).upper()
        self.device = dict(name="Page154Mounted-" + self.page["nonce"], udid=self.udid,
                           state="Shutdown", isAvailable=True)
        self.method = launcher.SELECTORS["passage"]
        self.summary = dict(totalTestCount=1, passedTests=1, failedTests=0, skippedTests=0, result="Passed",
                            devicesAndConfigurations=[{"device": {"deviceId": self.udid, "platform": "iOS Simulator"}}])
        self.case = dict(nodeType="Test Case", nodeIdentifier=self.method + "()", result="Passed")
        self.bundle = root / "bundle.xcresult"
        self.bundle.mkdir()
        self.enterContext(patch.dict(os.environ, {launcher.AUTHORIZATION: "1"}))
        self.command = self.enterContext(patch.object(launcher.subprocess, "run"))

    def devices(self, *rows):
        return {"devices": {"com.apple.CoreSimulator.SimRuntime.iOS-27-0": rows}}

    def test_requires_caller_authorization_before_any_command(self):
        for authorization in (None, "0", "yes"):
            if authorization is None:
                os.environ.pop(launcher.AUTHORIZATION)
            else:
                os.environ[launcher.AUTHORIZATION] = authorization
            with self.assertRaisesRegex(ValueError, "authorization"):
                launcher.run(self.args)
        self.command.assert_not_called()

    def test_rejects_unknown_busy_foreign_or_ambiguous_device_before_boot(self):
        for rows in ([], [self.device, self.device], [dict(self.device, state="Booted")],
                     [dict(self.device, state="Booting")], [dict(self.device, state="Unknown")],
                     [dict(self.device, name="Page154Mounted-" + "0" * 32)],
                     [dict(self.device, udid=str(uuid.uuid4()))], [dict(self.device, isAvailable=False)]):
            with self.subTest(rows=rows), patch.object(launcher, "command_json", return_value=self.devices(*rows)):
                with self.assertRaises(ValueError):
                    launcher.run(self.args)
        self.command.assert_not_called()

    def test_descriptor_cannot_preselect_or_skip_tests_or_supply_authorization(self):
        path = self.args.xctestrun
        data = plistlib.loads(path.read_bytes())
        for changes in (dict(OnlyTestIdentifiers=[self.method]), dict(SkipTestIdentifiers=[self.method]),
                        dict(IsUITestBundle=False), dict(EnvironmentVariables={launcher.AUTHORIZATION: "1"})):
            with self.subTest(changes=changes):
                altered = dict(data)
                altered[launcher.ui_build.BLUEPRINT] = dict(data[launcher.ui_build.BLUEPRINT], **changes)
                path.write_bytes(plistlib.dumps(altered))
                with self.assertRaises(ValueError):
                    launcher.run(self.args)
        self.command.assert_not_called()

    def test_rechecks_device_before_use_and_shuts_down_on_failure(self):
        with patch.object(launcher, "command_json", side_effect=[
                self.devices(self.device), self.devices(dict(self.device, name="other", state="Booted"))]):
            with self.assertRaises(ValueError):
                launcher.run(self.args)
        self.assertEqual([call.args[0][2] for call in self.command.call_args_list], ["boot", "bootstatus", "shutdown"])

    def test_result_must_be_exactly_one_requested_pass_on_owned_device(self):
        for summary, cases in (
            (dict(self.summary, totalTestCount=0, passedTests=0), []),
            (dict(self.summary, totalTestCount=2, passedTests=2), [self.case]),
            (dict(self.summary, skippedTests=1), [self.case]),
            (dict(self.summary, devicesAndConfigurations=[]), [self.case]),
            (dict(self.summary, devicesAndConfigurations=[{"device": {"deviceId": "other", "platform": "iOS Simulator"}}]), [self.case]),
            (self.summary, []), (self.summary, [self.case, self.case]),
            (self.summary, [dict(self.case, result="Failed")]),
            (self.summary, [dict(self.case, nodeIdentifier=launcher.SELECTORS["picker"])]),
            (self.summary, [dict(self.case, children=[dict(nodeType="Test Case Run", result="Passed")]*2)]),
        ):
            with self.subTest(cases=cases), patch.object(launcher, "command_json", side_effect=[summary, cases]):
                with self.assertRaises((ValueError, RuntimeError)):
                    launcher.check_result(self.bundle, self.udid, self.method)

    def test_reads_the_new_result_bundle_after_the_exact_selector(self):
        def run(command, **kwargs):
            if command[0] == "xcodebuild":
                self.assertEqual(kwargs["env"]["TEST_RUNNER_" + launcher.AUTHORIZATION], "1")
                self.assertIn("-only-testing:" + launcher.ui_build.BLUEPRINT + "/" + self.method, command)
                self.bundle = Path(command[command.index("-resultBundlePath") + 1])
                self.bundle.mkdir()
        self.command.side_effect = run
        with patch.object(launcher, "command_json", side_effect=[
            self.devices(self.device), self.devices(dict(self.device, state="Booted")),
            self.summary, {"testNodes": [self.case]}]) as query:
            launcher.run(self.args)
        for call, kind in zip(query.call_args_list[-2:], ("summary", "tests")):
            self.assertEqual(call.args[:5], ("xcrun", "xcresulttool", "get", "test-results", kind))
            self.assertIn(str(self.bundle), call.args)
        self.assertEqual(self.command.call_args_list[-1].args[0], ["xcrun", "simctl", "shutdown", self.udid])

    def test_picker_rejects_any_request_and_clears_pasteboard(self):
        status = dict(providerRequests=0, failureCode=None, rejections={})
        server = SimpleNamespace(config={"modelKey": "synthetic"}, request_count=1,
                                 first_authentication_rejection=None,
                                 protocol_state=SimpleNamespace(summary=lambda: status))
        with patch.object(launcher, "catalog_server") as provider:
            provider.return_value.__enter__.return_value = server, "loopback"
            with launcher.catalog_provider(self.udid) as endpoint:
                self.assertEqual(endpoint, "loopback")
            for requests, accepted in ((2, 0), (2, 1), (1, 1)):
                server.request_count = requests
                status["providerRequests"] = accepted
                with self.assertRaisesRegex(ValueError, "Unexpected model request"):
                    with launcher.catalog_provider(self.udid):
                        pass
        self.assertEqual(self.command.call_args_list[-1].kwargs["input"], b"")


class PickerStartup(unittest.TestCase):
    def test_real_fixture_starts_without_a_model_request(self):
        with patch.object(launcher, "pasteboard") as paste:
            with launcher.catalog_provider("mock") as endpoint:
                self.assertTrue(endpoint.startswith("https://127.0.0.1:"))
            self.assertEqual(paste.call_count, 2)
            self.assertTrue(paste.call_args.args[1] == b"")


class SourcePins(unittest.TestCase):
    def test_retained_tls_fixture_is_unchanged(self):
        fixed = json.loads((launcher.TOOLS / "CurrentAppleValidation/native-ui-retained-inputs.json").read_text())
        source = launcher.TOOLS / "AnyEngineValidation/HanlinProviderFixture/fixture.py"
        self.assertEqual(hashlib.sha256(source.read_bytes()).hexdigest(), fixed["fixedTLSFixtureSHA256"])

    def test_current_build_pins_all_mounted_test_bytes(self):
        builder = launcher.TOOLS / "PinkhaHostedAcceptance/build_current.py"
        pins = runpy.run_path(str(builder))["REQUIRED_TESTS"]
        path = "PinkhaStage1Acceptance/Tests/SemanticAnchorPage154MountedUITests.swift"
        source = (launcher.TOOLS.parent / path).read_bytes()
        self.assertEqual(pins[path], hashlib.sha256(source).hexdigest())
