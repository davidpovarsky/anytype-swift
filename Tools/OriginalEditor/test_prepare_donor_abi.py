"""Native staging inventory controls; synthetic receipts earn no native credit."""
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

from prepare_donor_abi import staging_lib_files


class RetainedStagingInventoryControls(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.donor = Path(self.tmp.name).resolve()
        self.path = self.donor / "build/original/execution.json"
        self.path.parent.mkdir(parents=True)
        self.source = "7" * 40
        self.original = {"schema": "otzaria.original-saved-body-retained-abi/1",
                         "consumer_source_sha": self.source}
        self.rows = [{"path": "Dependencies/Middleware/Lib.xcframework/explicit-fixture",
                      "bytes": 1, "sha256": "a" * 64}]
        self.qualification = {
            "status": "ACTUAL_ORIGINAL_FRAMEWORK_EXTERNAL_IMPORT_LINK_RESOURCES_PASS",
            "phase": "COMPLETE", "source_sha": self.source,
            "heart": {"schema": self.original["schema"], "status": "PASS",
                      "app_source_sha": self.source, "receipt_sha256": "b" * 64,
                      "full_sdk_accepted": False, "editor_ui_accepted": False,
                      "lib_files": self.rows}}
        self.policy = {"source_sha": self.source, "receipts": {
            "abi": {"sha256": "b" * 64},
            "debug_qualification": {"path": "build/original/execution.json"}}}
        self.bind()

    def bind(self):
        self.path.write_text(json.dumps(self.qualification))
        self.policy["receipts"]["debug_qualification"]["sha256"] = hashlib.sha256(
            self.path.read_bytes()).hexdigest()

    def test_retained_pointer_uses_its_exact_qualified_inventory(self):
        self.assertEqual(staging_lib_files(self.donor, self.policy, self.original), self.rows)

    def test_changed_qualification_bytes_are_rejected_before_staging(self):
        self.path.write_text(self.path.read_text() + " ")
        with self.assertRaisesRegex(ValueError, "qualification bytes differ"):
            staging_lib_files(self.donor, self.policy, self.original)

    def test_even_digest_bound_receipt_must_reference_the_exact_native_input(self):
        self.qualification["heart"]["receipt_sha256"] = "c" * 64
        self.bind()
        with self.assertRaisesRegex(ValueError, "does not bind"):
            staging_lib_files(self.donor, self.policy, self.original)

    def test_an_unknown_reference_schema_cannot_supply_a_file_inventory(self):
        self.original["schema"] = "unreviewed-reference"
        with self.assertRaisesRegex(ValueError, "no admitted file inventory"):
            staging_lib_files(self.donor, self.policy, self.original)

    def test_existing_direct_inventory_is_retained(self):
        self.assertIs(staging_lib_files(self.donor, self.policy, {"lib_files": self.rows}),
                      self.rows)
