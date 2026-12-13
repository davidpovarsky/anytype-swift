#!/usr/bin/env python3
"""Source controls using retained observations, not new Apple qualification."""
from __future__ import annotations

import argparse
import ast
import copy
import hashlib
import json
from pathlib import Path
import plistlib
import sys
import tempfile
import types
import unittest

sys.dont_write_bytecode = True
TOOLS = Path(__file__).resolve().parents[1]
ORIGINAL_SOURCE = Path(__file__).resolve().parents[3]
EVIDENCE = ORIGINAL_SOURCE / "docs/pinkha-wave3/20261213-v3-associated-domains-verifier/evidence"
BASE_SHA = "73ba567963ebc07caa4e4438e6bbb6fb434847d7bb1d13966ba87296e3f58a59"


def load(path, name):
    result = types.ModuleType(name)
    result.__file__ = str(path)
    exec(compile(path.read_bytes(), str(path), "exec"), result.__dict__)
    return result


class ExplicitProfileVerifierControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original_path = ORIGINAL_SOURCE / "Tools/OwnerRelease/release_contracts.py"
        assert hashlib.sha256(cls.original_path.read_bytes()).hexdigest() == BASE_SHA
        cls.old = load(cls.original_path, "profile_test_original")
        cls.new = load(TOOLS / "v3_release_contracts.py", "profile_test_selected")
        cls.mode = load(TOOLS / "v3_release_mode.py", "profile_test_mode")
        cls.entry = load(TOOLS / "run_v3_owner_release.py", "profile_test_entry")
        cls.runner = cls.entry.original_module(ORIGINAL_SOURCE / "Tools/OwnerRelease/run_owner_release.py")
        cls.post = cls.runner.module(ORIGINAL_SOURCE / "Tools/OwnerRelease/asc_internal_delivery.py",
                                    cls.runner.POST_UPLOAD_SHA, "profile_test_asc")
        cls.template = json.loads((TOOLS / "request.v3.inactive.json").read_bytes())
        cls.proof = json.loads((EVIDENCE / "r107-paired-physical-read02.json").read_bytes())
        cls.failed = json.loads((EVIDENCE / "current-apple-profile-qualification-1838.json").read_bytes())
        cls.key = "com.apple.developer.associated-domains"

    def test_observed_scalar_profile_and_signed_array_reproduce_old_failure(self):
        raw = (EVIDENCE / "r107-paired-physical-read02.json").read_bytes()
        self.assertEqual(hashlib.sha256(raw).hexdigest(),
                         "d679585f126d687adfb3b4e8c9f01c733049b37ec8f9e1b6b4f9b7f2f50674c4")
        signed_raw = (EVIDENCE / "r107-physical-signed-entitlements.plist").read_bytes()
        self.assertEqual(hashlib.sha256(signed_raw).hexdigest(),
                         "2423fd165950ad97b4dfc57dfb41e14bc78061e07e37310b90d27e7c7517ed5a")
        self.assertEqual(plistlib.loads(signed_raw), self.proof["signedEntitlements"])
        grant = self.proof["embeddedCMS"]["entitlements"][self.key]
        value = self.proof["signedEntitlements"][self.key]
        self.assertEqual(grant, "*")
        self.assertEqual(value, ["applinks:invite-stage.any.coop", "applinks:invite.any.coop"])
        self.assertFalse(self.old.permits(grant, value))
        self.assertFalse(self.new.permits(grant, value))  # Generic semantics are unchanged.
        self.assertTrue(self.new.permits_entitlement(self.key, grant, value))
        self.assertTrue(self.proof["ipaMemberHashesMatchOriginalReceiptAndPhysicalFiles"])
        self.assertFalse(self.proof["extractedBundleSignatureVerified"])
        self.assertFalse(self.proof["currentV3Qualified"])

    def test_only_two_grant_calls_and_one_key_specific_helper_change(self):
        baseline = self.original_path.read_text()
        selected = (TOOLS / "v3_release_contracts.py").read_text()
        old_nodes, new_nodes = ast.parse(baseline).body, ast.parse(selected).body
        additions = {"ORIGINAL_CONTRACTS_SHA256", "PROFILE_VERIFIER_KIND"}
        retained = []
        for node in new_nodes:
            if isinstance(node, ast.FunctionDef) and node.name == "permits_entitlement":
                continue
            if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name) and target.id in additions
                                                   for target in node.targets):
                continue
            retained.append(node)
        self.assertEqual(len(old_nodes), len(retained))
        for before, after in zip(old_nodes, retained):
            original = ast.get_source_segment(baseline, before)
            actual = ast.get_source_segment(selected, after)
            if isinstance(before, ast.FunctionDef) and before.name == "profile_check":
                original = original.replace("permits(grants[k],v)", "permits_entitlement(k,grants[k],v)")
            elif isinstance(before, ast.FunctionDef) and before.name == "entitlement_check":
                original = original.replace('permits(profile["Entitlements"][k],v)',
                                            'permits_entitlement(k,profile["Entitlements"][k],v)')
            self.assertEqual(actual, original, getattr(before, "name", type(before).__name__))
        self.assertEqual(self.new.ORIGINAL_CONTRACTS_SHA256, BASE_SHA)

    def test_other_keys_and_non_scalar_grants_retain_original_semantics(self):
        cases = [
            ("com.apple.security.application-groups", "*", ["group.com.itorah.shared"]),
            ("keychain-access-groups", "*", ["NA6HPWARQ2.shared"]),
            ("keychain-access-groups", ["NA6HPWARQ2.*"], ["NA6HPWARQ2.shared"]),
            ("com.apple.developer.networking.multicast", "*", True),
            ("com.apple.developer.networking.multicast", False, True),
            ("get-task-allow", False, True),
            ("aps-environment", "development", "production"),
            ("application-identifier", "OTHER.*", "NA6HPWARQ2.io.anytype.app.NA6HPWARQ2"),
            (self.key, ["applinks:invite-stage.any.coop"], self.proof["signedEntitlements"][self.key]),
            (self.key, "applinks:*", self.proof["signedEntitlements"][self.key]),
            (self.key, self.proof["signedEntitlements"][self.key], self.proof["signedEntitlements"][self.key]),
        ]
        for key, grant, value in cases:
            with self.subTest(key=key, grant=grant, value=value):
                self.assertEqual(self.new.permits_entitlement(key, grant, value), self.old.permits(grant, value))

    def test_scalar_wildcard_does_not_allow_malformed_or_wildcard_signed_claims(self):
        for value in (None, False, 1, "applinks:invite.any.coop", [], [""], [True], [1],
                      [["applinks:invite.any.coop"]], ["*"], ["applinks:*.any.coop"]):
            with self.subTest(value=value):
                self.assertFalse(self.new.permits_entitlement(self.key, "*", value))

    def test_actual_current_main_still_lacks_multicast_and_exact_signed_set_is_enforced(self):
        self.assertEqual(hashlib.sha256((EVIDENCE / "current-apple-profile-qualification-1838.json").read_bytes()).hexdigest(),
                         "c50edbd821762646278c82cecb5710207a55e09c56f85b4efe77e78246f44ed0")
        self.assertFalse(self.failed["passed"])
        owner = self.failed["owner"]
        expected = self.new.required_entitlements(owner, "Anytype")
        self.assertEqual(expected, self.old.required_entitlements(owner, "Anytype"))
        grants = self.failed["profiles"]["Anytype"]["actualEntitlements"]
        denied = {key for key, value in expected.items()
                  if key not in grants or not self.new.permits_entitlement(key, grants[key], value)}
        self.assertEqual(denied, {"com.apple.developer.networking.multicast"})
        with self.assertRaisesRegex(ValueError, "Effective signed entitlements differ"):
            self.new.entitlement_check(self.proof["signedEntitlements"], {"Entitlements": grants},
                                       expected, owner, "Anytype")
        # Negative control only: even an asserted expected signed set cannot
        # manufacture the missing physical profile grant.
        with self.assertRaisesRegex(ValueError, "not allowed by the actual embedded profile"):
            self.new.entitlement_check(expected, {"Entitlements": grants}, expected, owner, "Anytype")

    def test_explicit_loader_keeps_original_and_rejects_alias_or_pin_substitution(self):
        request = copy.deepcopy(self.template)
        request["profileVerifier"]["contracts"] = self.old.file_ref(TOOLS / "v3_release_contracts.py")
        self.runner.K = self.old
        selected = self.entry.selected_profile_contracts(self.runner, self.mode, request)
        self.assertIs(self.runner.K, self.old)
        self.assertEqual(Path(selected.__file__), TOOLS / "v3_release_contracts.py")
        self.assertEqual(hashlib.sha256(self.original_path.read_bytes()).hexdigest(), BASE_SHA)
        self.assertFalse(self.old.permits("*", self.proof["signedEntitlements"][self.key]))
        changed = copy.deepcopy(request)
        changed["profileVerifier"]["contracts"]["sha256"] = BASE_SHA
        with self.assertRaisesRegex(ValueError, "selection required"):
            self.entry.selected_profile_contracts(self.runner, self.mode, changed)
        with tempfile.TemporaryDirectory() as directory:
            alias = Path(directory) / "another.py"
            alias.write_bytes((TOOLS / "v3_release_contracts.py").read_bytes())
            changed = copy.deepcopy(request)
            changed["profileVerifier"]["contracts"] = self.old.file_ref(alias)
            with self.assertRaisesRegex(ValueError, "Actual explicit V3"):
                self.entry.selected_profile_contracts(self.runner, self.mode, changed)

    def test_historical_or_relabelled_qualification_is_rejected(self):
        request = copy.deepcopy(self.template)
        for claim in (self.failed, dict(self.failed, passed=True)):
            with self.assertRaisesRegex(ValueError, "absent or failed"):
                self.mode.validate_local_profile_claim(self.new, claim, request, self.mode.BASE_APP)
        claim = copy.deepcopy(self.failed)
        claim.update(schema="pinkha-v3-current-apple-profile-qualification-v2", passed=True,
                     profileVerifier={"kind": self.mode.PROFILE_VERIFIER_KIND,
                                      "sha256": BASE_SHA, "originalContractsSHA256": BASE_SHA})
        with self.assertRaisesRegex(ValueError, "absent or failed"):
            self.mode.validate_local_profile_claim(self.new, claim, request, self.mode.BASE_APP)

    def test_verifier_identity_is_bound_by_both_unchanged_phase_hashes(self):
        request = copy.deepcopy(self.template)
        self.assertFalse(request["ready"])
        self.assertEqual(request["qualifiedProducts"]["v3Context"], self.mode.context(request))
        baseline = self.runner.binding(request)
        self.assertEqual(baseline, self.post.release_binding(request))
        for field in ("kind", "originalContractsSHA256", "contracts"):
            changed = copy.deepcopy(request)
            changed["profileVerifier"][field] = {"control_changed": changed["profileVerifier"][field]}
            self.assertNotEqual(changed["qualifiedProducts"]["v3Context"], self.mode.context(changed))
            with self.assertRaisesRegex(ValueError, "selection required"):
                self.mode.profile_verifier_identity(changed)
            changed["qualifiedProducts"]["v3Context"] = self.mode.context(changed)
            self.assertNotEqual(self.runner.binding(changed), baseline)
            self.assertEqual(self.runner.binding(changed), self.post.release_binding(changed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--original-source", type=Path, default=ORIGINAL_SOURCE)
    parser.add_argument("--evidence", type=Path, default=EVIDENCE)
    args = parser.parse_args()
    ORIGINAL_SOURCE, EVIDENCE = args.original_source.resolve(strict=True), args.evidence.resolve(strict=True)
    result = unittest.TextTestRunner(verbosity=2).run(unittest.defaultTestLoader.loadTestsFromTestCase(ExplicitProfileVerifierControls))
    raise SystemExit(not result.wasSuccessful())
