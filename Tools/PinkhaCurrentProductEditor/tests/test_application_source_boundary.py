"""New pure editor control-boundary cases; never admit or execute a product.

This file is outside the runtime control closure and the original editor suite.
The source packet keeps it NOT_RUN until its separate bounded owner is approved.
"""
from pathlib import Path
import copy
import hashlib
import importlib.util
import json
import unittest

HERE = Path(__file__).resolve().parents[1]
PINS = {
    "hosted_editor_context.py": (13937, "3d5bfa47f431b5a8dad00a7da7f4dbf448783ebaea33d89278d286fa7e55497e", "e783f6e71da735d980b8ec8d2ba6f5d6ad207a4d"),
    "requests/current-editor.inactive.json": (18321, "c5210ef55cc2cda303cf7b7b17ca4be21097387a103683b8a65333f9eacd85fb", "6959037edf932ca9ef8a1aeebd808287a605e1d8"),
    "requests/current-editor.application.inactive.json": (21635, "d5c459b36a17198ea08d71ded722cf342edf08449e2e5807148786f0f9176dd0", "a492ce3ba428ce3a45b984224bdf78a0640c4deb"),
}


class ApplicationSourceBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = {}
        for name, expected in PINS.items():
            path = HERE / name
            if path.is_symlink() or path.resolve() != path:
                raise ValueError("Exact physical reviewed fixture source is required")
            body = path.read_bytes()
            actual = (len(body), hashlib.sha256(body).hexdigest(),
                      hashlib.sha1(b"blob " + str(len(body)).encode() + b"\0" + body).hexdigest())
            if actual != expected:
                raise ValueError("Whole reviewed boundary source differs: " + name)
            raw[name] = body
        spec = importlib.util.spec_from_file_location("reviewed_editor_context", HERE / "hosted_editor_context.py")
        cls.context = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(cls.context)
        cls.legacy = json.loads(raw["requests/current-editor.inactive.json"])
        cls.application = json.loads(raw["requests/current-editor.application.inactive.json"])

    def test_legacy_mode_keeps_empty_additional_admission_closure(self):
        value = copy.deepcopy(self.legacy)
        self.assertFalse(value["ready"])
        self.assertEqual(self.context.application_control_rows(value), {})
        self.assertNotIn("sourceMode", value["productContract"]["app"])
        self.assertEqual(value, self.legacy)

    def test_application_mode_requires_exact_two_shared_controls_without_product_credit(self):
        value = copy.deepcopy(self.application)
        self.assertEqual(self.context.application_control_rows(value), self.context.APPLICATION_CONTROLS)
        self.assertEqual(len(value["applicationControlFiles"]), 2)
        self.assertEqual(set(value["productContract"]["controls"]["sourceAdmissions"]),
                         {"application", "applicationStageCustody"})
        self.assertFalse(value["ready"])
        self.assertFalse(value["productContract"]["ready"])
        self.assertIsNone(value["productContract"]["app"]["receipt"])
        self.assertIsNone(value["productContract"]["app"]["application"]["inputSpecification"])
        self.assertEqual(value, self.application)

    def test_missing_replaced_or_extra_application_control_is_refused(self):
        for mutation in ("missing", "sha", "git", "extra"):
            with self.subTest(mutation=mutation):
                value = copy.deepcopy(self.application)
                rows = value["applicationControlFiles"]
                key = sorted(rows)[0]
                if mutation == "missing":
                    del rows[key]
                elif mutation == "sha":
                    rows[key]["sha256"] = "0" * 64
                elif mutation == "git":
                    rows[key]["gitBlob"] = "0" * 40
                else:
                    rows["Tools/PinkhaHostedMiniApps/companion_reuse_admission.py"] = copy.deepcopy(rows[key])
                with self.assertRaises(ValueError):
                    self.context.application_control_rows(value)

    def test_role_swap_foreign_repository_or_prebound_path_is_refused(self):
        for mutation in ("role", "repository", "path", "identity"):
            with self.subTest(mutation=mutation):
                value = copy.deepcopy(self.application)
                rows = value["productContract"]["controls"]["sourceAdmissions"]
                row = rows["application"]
                if mutation == "role":
                    rows["application"], rows["applicationStageCustody"] = rows["applicationStageCustody"], row
                elif mutation == "repository":
                    row["repository"] = "unreviewed/repository"
                elif mutation == "path":
                    row["path"] = "/unreviewed/prebound.py"
                else:
                    row["sha256"] = "0" * 64
                with self.assertRaises(ValueError):
                    self.context.application_control_rows(value)

    def test_legacy_injection_and_unknown_source_mode_are_refused(self):
        for mutation in ("controls", "admissions", "unknown"):
            with self.subTest(mutation=mutation):
                value = copy.deepcopy(self.legacy)
                if mutation == "controls":
                    value["applicationControlFiles"] = copy.deepcopy(self.application["applicationControlFiles"])
                elif mutation == "admissions":
                    value["productContract"]["controls"]["sourceAdmissions"] = copy.deepcopy(
                        self.application["productContract"]["controls"]["sourceAdmissions"])
                else:
                    value["productContract"]["app"]["sourceMode"] = "application-v2"
                with self.assertRaises(ValueError):
                    self.context.application_control_rows(value)


if __name__ == "__main__":
    unittest.main()
