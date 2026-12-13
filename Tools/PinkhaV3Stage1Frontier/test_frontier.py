"""Portable controls for the new lane adapter only; no Apple/product acceptance.

The small records below are synthetic unit inputs held in memory. They are never
written as a product admission, fixture receipt, runtime witness or native PASS.
"""
import base64
import copy
import hashlib
import json
import os
from pathlib import Path
import types
import unittest

import frontier


class CurrentFrontierControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.scope = frontier.load_scope()
        cls.pins = {row["path"]: row for row in cls.scope["originalAPIs"]}
        cls.originals = Path(os.environ["PINKHA_STAGE1_ORIGINALS"])
        cls.wave = frontier.original_wave(cls.read)
        cls.original = types.ModuleType("unit_only_original_startup")
        cls.startup_raw = cls.read(frontier.STARTUP)
        exec(compile(cls.startup_raw, frontier.STARTUP, "exec"), cls.original.__dict__)
        cls.original_map = copy.deepcopy(cls.original.STARTUP_LANES)
        cls.current = frontier.authoring_startup(cls.original, cls.startup_raw, cls.wave)

    @classmethod
    def read(cls, path):
        raw = (cls.originals / path).read_bytes()
        row = cls.pins[path]
        if len(raw) != row["bytes"] or hashlib.sha256(raw).hexdigest() != row["sha256"]:
            raise ValueError("Unit original source differs: " + path)
        return raw

    def authoring_unit_input(self):
        encode = lambda value: json.dumps(value, sort_keys=True).encode()
        binding = {"sourceSHA": frontier.APP, "runID": "101", "runAttempt": "1", "nonce": "a" * 32}
        udid = "11111111-2222-3333-4444-555555555555"
        fixture = {"spaceId": "unit-space", "universalDocuments": {"page": "unit-page"},
                   "manySourcesDocument": "unit-source"}
        environment = self.wave.fixture_environment("authoring", fixture, "en")
        environment.update(PINKHA_UI27_APP_LANGUAGE="en", PINKHA_UI27_SELECTION_SCOPE="WAVE15_ACCEPTANCE",
                           PINKHA_AUTHORING_APP_DATA_CONTAINER="/unit-only-never-executed")
        preparation = "SimulatorAcceptancePreparationTests/prepareRealUIFixture"
        admission = {"schema": "pinkha-combined-host-acceptance-admission-v1",
                     "executionEnvironment": "SentinelX-owned-Mac", "sourceCommit": frontier.APP,
                     "appLanguage": "en", "deviceType": "unit-device", "deviceFamily": "iphone"}
        prepared = {"status": "PASS", "testInvoked": True, "selected": [preparation],
                    "command_exit_code": 0, "passed": 1, "failed": 0, "skipped": 0,
                    "actual_devices": [{"deviceId": udid, "platform": "iOS Simulator"}],
                    "installedOriginalCode": {"codeCarriersSHA256": "b" * 64}}
        invocation = {"binding": binding, "argv": ["xcodebuild", "test-without-building",
                      "platform=iOS Simulator,id=" + udid, "-only-testing:AnytypeTests/" + preparation + "()"]}
        owned = {"udid": udid, "name": "F-Combined-" + binding["nonce"] + "-authoring",
                 "deviceType": "unit-device", "deviceFamily": "iphone"}
        return dict(lane="authoring", fixture_raw=encode(fixture), ui_environment=environment,
                    preparation_raw=encode(prepared), invocation_raw=encode(invocation),
                    admission_raw=encode(admission), owned_simulator_raw=encode(owned),
                    binding=binding, udid=udid, token="c" * 32, code_carriers_sha256="b" * 64)

    def test_authoring_extension_preserves_historical_rejection_and_raw_fixture(self):
        values = self.authoring_unit_input()
        with self.assertRaisesRegex(ValueError, "Only original Torah and editor"):
            self.original.startup_environment(**values)
        actual = self.current.startup_environment(**values)
        envelope = json.loads(actual["PINKHA_UI27_STARTUP_BINDING_JSON"])
        self.assertEqual(base64.b64decode(envelope["fixtureBase64"]), values["fixture_raw"])
        self.assertEqual(envelope["uiEnvironment"], values["ui_environment"])
        self.assertEqual(self.original.STARTUP_LANES, self.original_map)
        self.assertNotIn("authoring", self.original.STARTUP_LANES)

    def test_wrong_preparation_binding_device_code_and_language_are_rejected(self):
        mutations = [
            ("preparation_raw", "selected", ["SomeOtherSuite/prepare"]),
            ("preparation_raw", "skipped", 1),
            ("preparation_raw", "testInvoked", False),
            ("preparation_raw", "actual_devices", [{"deviceId": "other", "platform": "iOS Simulator"}]),
            ("preparation_raw", "installedOriginalCode", {"codeCarriersSHA256": "d" * 64}),
            ("admission_raw", "sourceCommit", "e" * 40),
            ("admission_raw", "appLanguage", "he"),
            ("owned_simulator_raw", "name", "F-Combined-other-authoring"),
        ]
        for field, key, value in mutations:
            with self.subTest(field=field, key=key):
                inputs = self.authoring_unit_input()
                record = json.loads(inputs[field]); record[key] = value
                inputs[field] = json.dumps(record).encode()
                with self.assertRaises(ValueError):
                    self.current.startup_environment(**inputs)

    def test_missing_duplicate_or_foreign_actual_invocation_is_rejected(self):
        for change in ("missing", "duplicate", "foreign-binding"):
            with self.subTest(change=change):
                inputs = self.authoring_unit_input()
                invocation = json.loads(inputs["invocation_raw"])
                if change == "missing": invocation["argv"].pop()
                elif change == "duplicate": invocation["argv"].append(invocation["argv"][-1])
                else: invocation["binding"]["nonce"] = "d" * 32
                inputs["invocation_raw"] = json.dumps(invocation).encode()
                with self.assertRaises(ValueError):
                    self.current.startup_environment(**inputs)

    def test_unbound_fixture_or_container_environment_is_rejected(self):
        for change in ("fixture", "container", "space"):
            with self.subTest(change=change):
                inputs = self.authoring_unit_input()
                environment = self.current.startup_environment(**inputs)
                if change == "container":
                    environment["PINKHA_AUTHORING_APP_DATA_CONTAINER"] = "/other-unit-only-path"
                elif change == "fixture":
                    envelope = json.loads(environment["PINKHA_UI27_STARTUP_BINDING_JSON"])
                    envelope["fixtureBase64"] = base64.b64encode(b"{}").decode()
                    environment["PINKHA_UI27_STARTUP_BINDING_JSON"] = json.dumps(envelope)
                with self.assertRaises(ValueError):
                    self.current.validate_startup_environment(environment, lane="authoring",
                        expected_space="foreign-unit-space" if change == "space" else "unit-space")

    def test_exact_lane_selection_rejects_silent_omissions(self):
        for lane in frontier.CORE_LANES:
            with self.subTest(lane=lane):
                frontier.validate_lane(self.scope, lane, self.wave)
                changed = copy.deepcopy(self.scope)
                changed["executableLanes"][lane]["selectors"].pop()
                with self.assertRaises(ValueError):
                    frontier.validate_lane(changed, lane, self.wave)
        for lane in ("inspector", "t5", "hanlin-native", "unknown"):
            with self.subTest(unimplemented=lane), self.assertRaises(ValueError):
                frontier.select(self.scope, lane)

    def test_original_properties_validators_are_present_in_extracted_namespace(self):
        fixture = {"spaceId": "unit-space", "universalDocuments": {"page": "unit-page"},
            "manySourcesDocument": "unit-header-12", "documents": {"chiddush": "u-c", "article": "u-a", "research": "u-r"},
            "setId": "unit-set", "universalSetId": "unit-mixed-set", "sourceHeaderCases": [],
            "types": {"chiddush": "u-tc", "article": "u-ta", "research": "u-tr"}, "universalTypes": {"page": "u-tp"}}
        with self.assertRaisesRegex(ValueError, "exactly four cases"):
            self.wave.fixture_environment("properties", fixture, "en")
        fixture["sourceHeaderCases"] = [{"count": count, "objectId": "unit-header-" + str(count),
            "labels": ["Genesis 2:" + str(i) for i in range(1, count + 1)]} for count in (0, 1, 2, 12)]
        with self.assertRaisesRegex(ValueError, "Type-switch fixture has an unknown schema"):
            self.wave.fixture_environment("properties", fixture, "en")

    def test_new_footnote_selector_does_not_replace_the_original_authoring_six(self):
        original = frontier.validate_lane(self.scope, "authoring", self.wave)
        added = frontier.validate_lane(self.scope, "footnote-navigation", self.wave)
        self.assertEqual(original["selectors"], [self.wave.LANES["authoring"]["suite"] + "/" + name
                         for name in self.wave.LANES["authoring"]["methods"]])
        self.assertEqual(len(original["selectors"]), 6)
        self.assertEqual(len(added["selectors"]), 1)
        self.assertTrue(set(original["selectors"]).isdisjoint(added["selectors"]))
        self.assertEqual(added["preparation"], original["preparation"])
        self.assertEqual(added["fixture"], original["fixture"])
        changed = copy.deepcopy(self.scope)
        changed["executableLanes"]["footnote-navigation"]["selectors"] = original["selectors"][:1]
        with self.assertRaises(ValueError):
            frontier.validate_lane(changed, "footnote-navigation", self.wave)

    def test_original_preservation_imports_and_binding_remain_available(self):
        module = frontier.original_preservation(self.read)
        binding = module.binding(frontier.APP, "101", "1", nonce="a" * 32)
        self.assertEqual(module.validate_binding(binding), binding)
        self.assertEqual(module.binding_from_environment(module.binding_environment(binding)), binding)
        self.assertEqual(module.METHOD, "TorahStage2TypePreservationTests/verifyExistingTypeRoundtrip")
        self.assertTrue(callable(module.freeze) and callable(module.install_for_postflight)
                        and callable(module.validate_result))


if __name__ == "__main__":
    unittest.main()
