"""New pure admission boundaries; no installer/resolver/native/App execution."""
import copy
import hashlib
import importlib.util
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("application_inputs_under_test", ROOT / "after/application_inputs.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class ApplicationInputBoundaries(unittest.TestCase):
    def seed_case(self):
        original = (ROOT / "before/main56-original-seed.json").read_bytes()
        historical = json.loads((ROOT / "before/current-main56-inputs.json").read_bytes())
        value = original
        operations = []
        for row in historical["operations"]:
            before, after = row["before"].encode(), row["after"].encode()
            self.assertEqual(value.count(before), 1)
            offset = value.index(before)
            operations.append({"offset": offset, "before": row["before"], "after": row["after"]})
            value = value[:offset] + after + value[offset + len(before):]
        old_rows = {r["identity"]:r for r in json.loads(original)["pins"]}
        new_rows = {r["identity"]:r for r in json.loads(value)["pins"]}
        pin = lambda b: {"bytes":len(b), "sha256":module.digest(b), "gitBlob":module.git_blob(b)}
        return original, value, {
            "originalSeed":pin(original), "authoredInputSeed":pin(value),
            "seedOperations":operations, "approvedPins":historical["approvedPins"],
            "seedPinChanges":[{"identity":k,"before":old_rows.get(k),"after":new_rows.get(k)}
                              for k in sorted(old_rows) if old_rows[k] != new_rows[k]],
        }

    def test_authored_seed_preserves_whole_original_nonpin_metadata(self):
        original, expected, specification = self.seed_case()
        frozen = copy.deepcopy(specification)
        result, changes = module.authored_seed(original, specification)
        self.assertEqual(result, expected)
        self.assertEqual(json.loads(result)["originHash"], json.loads(original)["originHash"])
        self.assertEqual([c["identity"] for c in changes], ["swift-asn1", "torahinspectorkit"])
        self.assertEqual(specification, frozen)
        # Even a self-consistent repinned whole seed may not change originHash.
        bad = copy.deepcopy(specification)
        old_hash = json.loads(original)["originHash"]
        changed = expected.replace(old_hash.encode(), b"f" * 64, 1)
        bad["seedOperations"].append({"offset":expected.index(old_hash.encode()),"before":old_hash,"after":"f"*64})
        bad["authoredInputSeed"] = {"bytes":len(changed),"sha256":module.digest(changed),"gitBlob":module.git_blob(changed)}
        with self.assertRaisesRegex(ValueError, "non-pin metadata"):
            module.authored_seed(original, bad)
        bad = copy.deepcopy(specification)
        bad["seedPinChanges"] = bad["seedPinChanges"][:1]
        with self.assertRaisesRegex(ValueError, "full-row pin differences"):
            module.authored_seed(original, bad)

    def test_complete_graph_rejects_extra_missing_duplicate_and_changed_remote(self):
        _, raw, specification = self.seed_case()
        expected = specification["approvedPins"]
        self.assertEqual(len(module.graph_rows(raw, expected)[1]), 56)
        value = json.loads(raw)
        variants = []
        missing = copy.deepcopy(value); missing["pins"].pop(); variants.append(missing)
        duplicate = copy.deepcopy(value); duplicate["pins"].append(duplicate["pins"][0]); variants.append(duplicate)
        extra = copy.deepcopy(value); row = copy.deepcopy(extra["pins"][0]); row["identity"]="unreviewed-extra"; extra["pins"].append(row); variants.append(extra)
        moved = copy.deepcopy(value); moved["pins"][0]["location"]="https://example.invalid/other"; variants.append(moved)
        changed = copy.deepcopy(value); changed["pins"][0]["state"]["revision"]="f"*40; variants.append(changed)
        for variant in variants:
            with self.subTest(variant=variant["pins"][-1]["identity"]), self.assertRaises(ValueError):
                module.graph_rows(json.dumps(variant).encode(), expected)

    def test_whole_inventory_rejects_resource_mode_link_and_membership_drift(self):
        baseline = {"AI_HLY/Resources": {"kind":"directory","mode":0o755},
            "AI_HLY/Resources/a.bin": {"kind":"file","mode":0o644,"bytes":5,"sha256":"1"*64},
            "Vendor/Framework/Versions/Current": {"kind":"symlink","mode":0o777,"bytes":1,"sha256":"2"*64,"target":"A"}}
        self.assertEqual(module.same_inventory(baseline, copy.deepcopy(baseline))["rows"], 3)
        for name, field, value in [("AI_HLY/Resources", "mode", 0o700),
                                   ("AI_HLY/Resources/a.bin", "sha256", "3"*64),
                                   ("Vendor/Framework/Versions/Current", "target", "B")]:
            after = copy.deepcopy(baseline); after[name][field] = value
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "inventory changed"):
                module.same_inventory(baseline, after)
        extra = copy.deepcopy(baseline); extra["AI_HLY/unreviewed.txt"] = dict(baseline["AI_HLY/Resources/a.bin"])
        with self.assertRaises(ValueError): module.same_inventory(baseline, extra)

    def test_inactive_inputs_stop_before_owner_import_or_filesystem_creation(self):
        raw = (ROOT / "after/application-inputs.json").read_bytes()
        calls = []
        def read(path): calls.append(path); return raw
        host = {"SOURCE":Path("/not-an-execution-source"), "ROOT":Path("/not-an-owned-run"),
                "EVIDENCE":Path("/not-evidence"), "read_regular":read}
        with self.assertRaisesRegex(ValueError, "not activated"):
            module.ApplicationInputs(host, {"applicationInputsSHA256":module.digest(raw)})
        self.assertEqual(calls, [host["SOURCE"] / module.INPUT_PATH])

    def test_legacy_product_and_packages_marker_are_not_application_acceptance(self):
        contract = json.loads((ROOT / "before/application-source.json").read_bytes())
        contract["ready"] = True
        contract["revision"] = "a" * 40
        historical_marker = {"revision":"2aeabcff4035ae1c2b2171a884e977faea7005c5", "files":{}}
        with self.assertRaisesRegex(ValueError, "historical package marker"):
            module.validate_application_record(historical_marker, contract, {}, {}, None)
        specification = {"ready":True,"sourceMode":"application-v1","sdkSourceCommit":"a"*40}
        def no_read(row): self.fail("A rejected legacy receipt must not read product originals")
        with self.assertRaisesRegex(ValueError, "historical packages-v1"):
            module.admit_application_product_inputs({"status":"PASS_HOSTED_CURRENT_MAIN_AND_COMPLETE_UI_BUILD_NOT_ACCEPTANCE"},
                no_read, json.dumps(specification).encode(), json.dumps(contract).encode())

