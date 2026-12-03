"""Fixture-only admission boundaries; never invokes codesign or Keychain."""
import copy
import unittest
from inspect_signed_hosts import Refusal, validate_configuration, validate_observations

class SignedHostAdmissionTests(unittest.TestCase):
    def test_admission_boundaries(self):
        group = "group.example.pro02.synthetic"
        configuration = {
            "schema": "pinkha-managed-identity-signed-host-input/1",
            "runID": "04924386-0f12-4c30-a672-a366b44f5a83",
            "platform": "macOS", "expectedTeamID": "ABCDE12345", "accessGroup": group,
            "hosts": [{"role": role, "app": "/synthetic/" + role + ".app",
                       "bundleID": "example.synthetic." + role, "sourceCommit": "1" * 40}
                      for role in ("pinkha", "notebook", "otzaria")]}
        validate_configuration(configuration)
        observations = [{
            "role": item["role"], "bundleID": item["bundleID"],
            "codeSignIdentifier": item["bundleID"], "teamID": "ABCDE12345",
            "signatureVerified": True, "platform": "macOS",
            "entitlements": {
                "com.apple.developer.team-identifier": "ABCDE12345",
                "application-identifier": "ABCDE12345." + item["bundleID"],
                "com.apple.security.application-groups": [group]}}
            for item in configuration["hosts"]]
        with self.subTest("registered_app_group_is_direct_keychain_group"):
            validate_observations(configuration, observations)
        with self.subTest("explicit_keychain_access_group_is_supported"):
            changed = copy.deepcopy(observations)
            for item in changed:
                item["entitlements"].pop("com.apple.security.application-groups")
                item["entitlements"]["keychain-access-groups"] = [group]
            validate_observations(configuration, changed)
        mutations = (
            ("wrong_actual_team", lambda rows: rows[1].update(teamID="OTHER12345")),
            ("same_service_without_group", lambda rows:
                rows[1]["entitlements"].pop("com.apple.security.application-groups")),
            ("wrong_actual_bundle", lambda rows: rows[1].update(codeSignIdentifier="example.other")),
            ("unsigned_bundle", lambda rows: rows[2].update(signatureVerified=False)),
            ("simulator_is_not_device_gate", lambda rows: rows[2].update(platform="iOSSimulator")),
            ("unexpanded_entitlement", lambda rows:
                rows[0]["entitlements"].update({"keychain-access-groups": ["ABCDE12345.*"]})),
        )
        for name, mutate in mutations:
            with self.subTest(name):
                changed = copy.deepcopy(observations)
                mutate(changed)
                with self.assertRaises(Refusal):
                    validate_observations(configuration, changed)
        with self.subTest("same_bundle_cannot_be_three_hosts"):
            changed = copy.deepcopy(configuration)
            changed["hosts"][2]["bundleID"] = changed["hosts"][0]["bundleID"]
            with self.assertRaises(Refusal):
                validate_configuration(changed)
        with self.subTest("excluded_reader_must_lack_actual_group"):
            changed = copy.deepcopy(configuration)
            outsider = dict(changed["hosts"][0], role="excludedReader",
                            bundleID="example.synthetic.excluded", app="/synthetic/excluded.app")
            changed["hosts"].append(outsider)
            validate_configuration(changed)
            row = copy.deepcopy(observations[0])
            row.update(role="excludedReader", bundleID=outsider["bundleID"],
                       codeSignIdentifier=outsider["bundleID"])
            row["entitlements"]["application-identifier"] = "ABCDE12345." + outsider["bundleID"]
            with self.assertRaises(Refusal):
                validate_observations(changed, observations + [row])
            row["entitlements"].pop("com.apple.security.application-groups")
            validate_observations(changed, observations + [row])

if __name__ == "__main__":
    unittest.main()
