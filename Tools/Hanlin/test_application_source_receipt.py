"""Consumer source controls using the actual owner-selected Hanlin Git objects.

Run with PINKHA_HANLIN_ORIGINAL_SOURCE naming the reviewed original repository.
No SDK generation, native installation, package resolution or app runtime occurs.
"""
from __future__ import annotations
import copy
import json
import os
from pathlib import Path
import tempfile
import unittest

import application_source as source


@unittest.skipUnless(os.environ.get("PINKHA_HANLIN_ORIGINAL_SOURCE"),
                     "Requires the actual owner-selected original Hanlin Git repository")
class OriginalReceiptTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = Path(os.environ["PINKHA_HANLIN_ORIGINAL_SOURCE"])
        cls.path = Path(__file__).with_name("application-source.json")
        cls.contract, _ = source.read_contract(cls.path)
        cls.graph = source.verify_original_graph(cls.repo, cls.contract)

    def read_candidate(self, candidate):
        with tempfile.TemporaryDirectory(prefix="pinkha-hanlin-contract-") as directory:
            path = Path(directory) / "contract.json"
            path.write_text(json.dumps(candidate), encoding="utf-8")
            return source.read_contract(path)

    def candidate_profile(self):
        # An explicit negative-test metadata fixture, not generated SDK evidence.
        value = copy.deepcopy(self.graph)
        value["selectedProducts"] = self.contract["products"]
        return value

    def test_reads_actual_committed_generator_receipt_and_products(self):
        self.assertEqual(self.contract["schema"], source.RECEIPT_SCHEMA)
        self.assertEqual(self.graph["inputs"], self.contract["manifestInputs"])
        self.assertTrue({"HanlinTorahTools", "HanlinExternalBridge", "HanlinExternalBridgeUI"}
                        .issubset(self.contract["products"]))
        self.assertTrue(set(self.contract["products"]).issubset(self.graph["products"]))
        self.assertFalse(self.contract["runtimeAcceptance"])

    def test_binds_every_input_to_actual_immutable_git_bytes(self):
        for name, expected in self.contract["manifestInputs"].items():
            with self.subTest(path=name):
                raw = source.git(self.repo, "show", self.contract["revision"] + ":" + name)
                self.assertEqual(source.digest(raw), expected)

    def test_every_host_source_matches_the_selected_commit(self):
        # A producer pin change can leave the manifest graph intact while the host APIs change.
        for name, row in self.contract["requiredOriginalSource"].items():
            with self.subTest(path=name):
                ref = self.contract["revision"] + ":" + name
                source.verify_blob(source.git(self.repo, "show", ref), row, name)
                self.assertEqual(source.git(self.repo, "rev-parse", ref).decode().strip(), row["gitBlob"])

    def test_rejects_omitted_original_input(self):
        value = copy.deepcopy(self.contract)
        del value["manifestInputs"]["Packages/HanlinTorahTools/Package.swift"]
        with self.assertRaisesRegex(ValueError, "committed original generator inputs"):
            source.verify_original_graph(self.repo, value)

    def test_rejects_added_uncommitted_manifest(self):
        value = copy.deepcopy(self.contract)
        value["manifestInputs"]["Packages/Unreviewed/Package.swift"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "committed original generator inputs"):
            source.verify_original_graph(self.repo, value)

    def test_rejects_changed_original_receipt_identity(self):
        value = copy.deepcopy(self.contract)
        value["originalGeneratedManifest"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "Original source identity mismatch"):
            source.verify_original_graph(self.repo, value)

    def test_rejects_a_product_absent_from_original_producer(self):
        value = copy.deepcopy(self.contract)
        value["products"] = sorted(value["products"] + ["NotAnOriginalProduct"])
        with self.assertRaisesRegex(ValueError, "absent from the committed original graph"):
            source.verify_original_graph(self.repo, value)

    def test_receipt_is_mandatory_and_legacy_contracts_keep_nineteen_manifest_gate(self):
        value = copy.deepcopy(self.contract)
        del value["originalGeneratedManifest"]
        with self.assertRaisesRegex(ValueError, "committed original generator receipt"):
            self.read_candidate(value)
        value["schema"] = source.SCHEMA
        with self.assertRaisesRegex(ValueError, "nineteen"):
            self.read_candidate(value)

    def test_rejects_missing_original_dynamic_package_boundary(self):
        value = self.candidate_profile()
        self.assertTrue(value["retainedPackages"])
        value["retainedPackages"] = value["retainedPackages"][1:]
        with self.assertRaisesRegex(ValueError, "retainedPackages"):
            source.verify_generated_profile(value, self.contract, self.graph)

    def test_rejects_changed_original_edge_count_or_application_source_count(self):
        for key in ("localPackageEdgesRemaining", "localPackageEdgesInClosure", "applicationSourceCount"):
            with self.subTest(key=key):
                value = self.candidate_profile()
                value[key] += 1
                with self.assertRaisesRegex(ValueError, key):
                    source.verify_generated_profile(value, self.contract, self.graph)

    def test_rejects_a_different_selected_product_profile(self):
        value = self.candidate_profile()
        value["selectedProducts"] = self.contract["products"][:-1]
        with self.assertRaisesRegex(ValueError, "different application/product scope"):
            source.verify_generated_profile(value, self.contract, self.graph)


if __name__ == "__main__":
    unittest.main(verbosity=2)
