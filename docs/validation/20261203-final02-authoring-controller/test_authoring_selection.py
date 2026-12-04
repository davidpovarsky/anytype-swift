import importlib.util
import json
from pathlib import Path
import sys
import unittest

original_path, candidate_path = map(Path, sys.argv[1:3])
sys.path.insert(0, str(original_path.parent))
sys.path.insert(0, str(original_path.parent.parent / "PinkhaNativeDerived"))

def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module

original = load("original_wave15", original_path)
candidate = load("candidate_wave15", candidate_path)
EXPECTED = [
    "PinkhaAuthoringAcceptanceUITests/testBasketAndAnchoredQuestionSurviveColdRelaunch",
    "PinkhaAuthoringAcceptanceUITests/testFootnoteNavigationAndNativeUndo",
    "PinkhaAuthoringAcceptanceUITests/testOriginalQuickCaptureDraftSurvivesColdRelaunch",
    "PinkhaAuthoringAcceptanceUITests/testNativeExportFilesAndShareControls",
    "PinkhaAuthoringAcceptanceUITests/testNativeLockDisablesResearchWrites",
]

class AuthoringSelectionControls(unittest.TestCase):
    def test_existing_selections_are_unchanged(self):
        for lane in original.LANES:
            self.assertEqual(candidate.LANES[lane], original.LANES[lane])
            for device in ("iphone", "ipad"):
                for language in (("en", "he") if lane == "editor" else ("en",)):
                    self.assertEqual(candidate.plan(lane, device, language),
                                     original.plan(lane, device, language))

    def test_exact_authoring_selection_keeps_original_preparation(self):
        for device in ("iphone", "ipad"):
            value = candidate.plan("authoring", device, "en")
            self.assertEqual(value["methods"], EXPECTED)
            self.assertEqual(value["expected_preparation_executions"], 1)
            self.assertEqual(value["expected_ui_executions"], len(EXPECTED))
            self.assertFalse(value["release_accepted"])
            self.assertFalse(value["full_matrix_accepted"])
        for key in ("preparation", "preparation_environment", "fixture"):
            self.assertEqual(candidate.LANES["authoring"][key], original.LANES["quote-drop"][key])

    def test_unqualified_language_device_and_selection_are_rejected(self):
        for args in [("authoring", "iphone", "he"), ("authoring", "mac", "en"),
                     ("unqualified-authoring", "iphone", "en")]:
            with self.assertRaises(ValueError):
                candidate.plan(*args)

    def test_original_fixture_separation_remains_required(self):
        fixture = {"spaceId": "owned-space", "universalDocuments": {"page": "owned-page"},
                   "manySourcesDocument": "owned-source"}
        self.assertEqual(candidate.fixture_environment("authoring", fixture, "en"),
                         original.fixture_environment("quote-drop", fixture, "en"))
        for bad in [
            dict(fixture, spaceId=""),
            dict(fixture, manySourcesDocument="owned-page"),
            dict(fixture, universalDocuments={}),
        ]:
            with self.assertRaises(ValueError):
                candidate.fixture_environment("authoring", bad, "en")

    def test_final_branch_still_requires_exact_actual_identity(self):
        sha = "a" * 40
        branch = "codex/chatgpt-wave15-final-20261125"
        candidate.require_source_identity(sha, sha, branch, "refs/heads/" + branch)
        for head, expected, requested, ref in [
            ("b" * 40, sha, branch, "refs/heads/" + branch),
            (sha, sha, branch, "refs/heads/unqualified"),
            (sha, sha, "unqualified", "refs/heads/unqualified"),
        ]:
            with self.assertRaises(ValueError):
                candidate.require_source_identity(head, expected, requested, ref)

result = unittest.TextTestRunner(verbosity=2).run(
    unittest.defaultTestLoader.loadTestsFromTestCase(AuthoringSelectionControls))
print(json.dumps({"scope": "Actual controller functions; source/plan controls only, no app/native/UI execution",
                  "tests": result.testsRun, "failures": len(result.failures),
                  "errors": len(result.errors), "skipped": len(result.skipped)}))
sys.exit(0 if result.wasSuccessful() else 1)
